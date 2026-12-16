# EXP-0038 — Lagged positioning × 5m aggressor flow, depth response and acceptance

## Status
Completed successfully. GitHub Actions run [49854264710](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49854264710); artifact 17024518747. A second push-triggered duplicate run was queued by the separate file commits; the first complete run is the accepted result.

## Question
Does lagged hourly OI and public account/top-trader positioning change how 5m aggressive buyer/seller flow should be interpreted when combined with price progress, opposing visible-depth response and bar-close acceptance?

## Data and coverage audit
- Reused the EXP-0014 all-market-time panel: 8,800 completed 5m rows.
- 1,076 high/extreme-flow events met the predeclared event definition.
- 1,031 events had matched controls; 8,042 matched event/direction/horizon outcome rows; 27 events could not be matched because pre-match features/control support were incomplete.
- A globally selected 30-minute-spaced sample contained 461 events.
- Hourly OI, all-account ratio, top-trader account ratio and top-trader position ratio each appeared on 5,151 of 8,800 5m rows (58.53%), with usable lagged context from 2026-10-13 17:00 UTC through 2026-10-31 16:00 UTC. Before that time these values remain missing, not zero.
- Positioning values were already joined to the 5m panel with EXP-0014's conservative one-hour publication lag.
- Flow thresholds used past-only 288 completed 5m bars (24h), minimum 96 observations, separately within contiguous segments.
- Event controls: same UTC date and half-hour, at least 10 minutes away, up to three nearest non-event controls, matched on prior-bar volatility, spread, returns, ATR, depth and EMA distance.

## What was measured
Event labels combine:
- aggressor side (buyer/seller);
- high/extreme absolute signed flow;
- weak/opposed versus strong aggressor-aligned price progress;
- replenishing versus non-replenishing opposing 10-level average depth proxy;
- close location in the 5m candle (near high/low extreme versus middle).

Position context is OI up/down/flat-or-missing and relative log differences between top-account and all-account ratios, and top-position and top-account ratios.

The close-location field is a coarse bar-acceptance proxy. It does not establish acceptance/rejection at a specific profile level. Positive opposing-depth change is a visible replenishment proxy, not proof of a market maker posting orders.

## Broad matched-control results
These aggregate rows combine many different event/positioning classes; they are useful as a sanity check, not a standalone trade rule.

| Period | Side | Horizon | Events | Event mean | Control mean | Difference |
|---|---:|---:|---:|---:|---:|---:|
| Oct 1–20 development | Long | 15m | 685 | -2.51 | -2.67 | +0.17 |
| Oct 1–20 development | Long | 30m | 683 | -2.70 | -2.31 | -0.39 |
| Oct 1–20 development | Long | 60m | 674 | -3.68 | -3.49 | -0.20 |
| Oct 1–20 development | Long | 180m | 640 | -7.51 | -8.95 | +1.44 |
| Oct 1–20 development | Short | 15m | 685 | -1.47 | -1.31 | -0.17 |
| Oct 1–20 development | Short | 30m | 683 | -1.25 | -1.62 | +0.37 |
| Oct 1–20 development | Short | 60m | 674 | -0.18 | -0.38 | +0.20 |
| Oct 1–20 development | Short | 180m | 640 | +3.89 | +5.34 | -1.45 |
| Oct 21–31 previously inspected | Long | 15m | 346 | -0.08 | -5.14 | +5.06 |
| Oct 21–31 previously inspected | Long | 30m | 344 | +0.99 | -4.10 | +5.08 |
| Oct 21–31 previously inspected | Long | 60m | 340 | +1.83 | -2.45 | +4.29 |
| Oct 21–31 previously inspected | Long | 180m | 309 | -3.51 | -4.66 | +1.15 |
| Oct 21–31 previously inspected | Short | 15m | 346 | -3.90 | +1.22 | -5.12 |
| Oct 21–31 previously inspected | Short | 30m | 344 | -4.92 | +0.23 | -5.16 |
| Oct 21–31 previously inspected | Short | 60m | 340 | -5.69 | -1.39 | -4.30 |
| Oct 21–31 previously inspected | Short | 180m | 309 | -0.08 | +1.07 | -1.15 |

The broad event-control difference changes dramatically between the development and already-inspected later segment. That is a regime/period instability warning, not evidence that the later-segment long side is a usable edge. Outcomes are still overlapping across event timestamps and reuse controls.

## Non-overlap sensitivity
A global 30-minute event-spacing filter reduces the event sample to 461 unique events. The development-period long difference is approximately flat at 15/30/60m (-0.37/+0.09/+0.01bps) and +1.42bps at 180m; short differences are +0.37/-0.09/-0.01/-1.43bps. In Oct21–31, long differences are +3.28/+3.06/+3.09/+0.83bps and short differences -3.29/-3.08/-3.07/-0.79bps. The sharp split reversal remains. This non-overlap file is an event subset, not a fully independent portfolio replay; event forward paths can still overlap at horizons longer than 30m.

## Subgroup and multiple-testing audit
- The output contains 1,354 detailed positioning × event-class × side × horizon × split rows. Many cells are sparse; median group size is only 3 events and the 75th percentile is 7.
- Only 110 rows had enough active dates for the script's minimum eight-date daily bootstrap. 42 of those had BH-adjusted q-values below 0.05, but the corresponding groups are fragmented, with event counts often around 10–25 and no stable replicated rule.
- Several apparently large positive subgroup differences occur only in Oct21–31, while closely related flow/depth/acceptance variants change magnitude or sign. Other positive cells occur in development but not later. This is exactly the type of subgroup mining that can create false discoveries in a wide interaction grid.
- The broad matched-control comparison and 30m-spaced sensitivity show substantial period dependence. No single positioning × flow × depth × acceptance combination demonstrates robust same-direction behaviour across both splits.

## Interpretation: what this does and does not tell us about participants
1. **Aggressive volume is not enough.** The market's response depends on how much price progress accompanies it and what the opposing visible depth does.
2. **Flow with progress is not automatically continuation.** A strong close in the direction of aggressive flow can still be followed by adverse outcomes; a close back from the extreme can be consistent with rejection, but is not a direct stop-hunt observation.
3. **Hourly positioning is context, not a trigger.** The public ratios are population-level long/short tilts, not participant identities, signed net exposure or a map of individual stops.
4. **Depth replenishment is ambiguous.** It may reflect new displayed liquidity, repricing or other book changes; these data cannot prove who replenished or whether it was executed/cancelled.
5. **No institutional plan is directly observable.** These footprints can be consistent with inventory management, absorption, momentum participation or hedging. The study cannot distinguish those explanations with certainty.

## Decision
**No strategy promotion.** EXP-0038 is a useful joined behaviour map, but it does not produce a robust long/short edge. The large later-period directional asymmetry does not replicate in development and should not be converted into a trading rule.

Do not claim ten high-confidence trades from this result. Do not promote any subgroup based on q-value alone. Before a future candidate is considered, it must be frozen before a genuinely unseen period, replayed with exact quote-side execution, dynamic structural stop/target/trailing logic, actual fee assumptions and funding cashflows, and tested with realistic latency, queue and impact sensitivity.

## Limitations
- Hourly OI and ratios only cover part of October; no intrahour inference is possible and earlier values remain missing.
- October 21–31 was already inspected and is not a pristine holdout.
- 5m forward panel outcomes use the EXP-0014 spread-crossed +2bps stress convention, not queue-aware fills or exact dynamic exits.
- No account-specific fee tier, exact funding cashflows, queue priority, latency, partial fills or market impact.
- No dedicated historical liquidation feed; stops/liquidations are not directly identified.
- Visible depth change cannot separate cancellations from executions or identify a liquidity provider.
- Daily cluster bootstrap does not remove all dependence; event outcomes and controls can still overlap/repeat.

## Files
- Script: `scripts/analyze_exp0038_positioning_flow_structure.py`
- Workflow: `.github/workflows/exp0038-positioning-flow-structure.yml`
- Plan: `research/strategy-lab/EXP-0038-positioning-flow-structure-plan.md`
- Artifact: [17024518747](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49854264710)
