# EXP-0045C — Pre-signal matched-control pool feasibility audit

**Status:** 30-minute matched sample generated; no forward outcomes read.  
**Workflow:** [50124370194](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50124370194)  
**Artifact:** 17148796742.  
**Inputs:** EXP-0014 5m panel (8,800 rows) and EXP-0043 October opportunity catalogue (2,892 rows).

## 1. Matching design

Each rejection event is joined to the last completed 5m panel row whose close equals the signal bar's start. This ensures matching covariates are strictly pre-signal. The signal bar, rejection geometry, signal-bar flow, and all forward outcomes are not used.

The candidate control pool:
- contains complete 5m bars from the same UTC date and same 6-hour UTC session as the event;
- has a maximum absolute UTC-hour difference of two hours;
- excludes every timestamp in the EXP-0043 catalogue, not only rejection families;
- excludes any candidate control whose forward interval overlaps a rejection-event forward interval;
- uses a control timestamp once and keeps selected control outcome windows mutually non-overlapping.

Eight pre-signal covariates are used: trailing 30m realised volatility, prior completed 12-bar range width, prior completed 5m signed-flow imbalance, spread, log bid/ask top-of-book depth, and log bid/ask depth within 5 bps. Each feature has a 0.75 global-standard-deviation caliper. Matching is 1:1, without replacement, using greedy global minimum standardized Euclidean distance. This is a feasibility/selection method, not an outcome-optimized procedure.

The first stricter audit used exact UTC-hour matching and found only 15 pairs (workflow 50124005158). The frozen design calls for same date and session; the corrected implementation therefore uses the 6-hour session with a hard two-hour UTC-hour caliper. No outcome was read in either run.

## 2. Primary 30-minute matched cohort

| Stage | Count |
|---|---:|
| EXP-0043 high/low rejection catalogue events | 1,111 |
| Events with a valid pre-signal panel row | 1,099 |
| Events retained after 30m non-overlap purge | 658 |
| Candidate non-event 5m bars before event-window purge | 6,140 |
| Candidate controls after event-window purge | 1,876 |
| 1:1 matched event/control pairs | 97 |
| Unmatched retained events | 561 |

The 97 pairs comprise 55 high-rejection shorts and 42 low-rejection longs, spanning 30 October dates. One date (October 19) has no matched pair. The 97 controls are unique, and selected control outcome windows do not overlap each other. The 30-minute control windows do not overlap any rejection-event forward window.

Only 97/658 (14.7%) retained events found a match under the frozen date/session, caliper and no-reuse rules. The matched cohort is therefore a selected subset, not a representative sample of all rejection events. Report attrition and do not generalize to the unmatched events.

## 3. Pre-signal balance

Standardized mean differences (event minus matched control):

| Covariate | SMD |
|---|---:|
| Trailing 30m realised volatility | -0.051 |
| Prior 12-bar range width | -0.160 |
| Prior completed 5m flow imbalance | +0.029 |
| Spread | +0.002 |
| Log bid top-book depth | +0.100 |
| Log ask top-book depth | -0.058 |
| Log bid depth within 5 bps | +0.075 |
| Log ask depth within 5 bps | -0.034 |

All absolute SMDs are below 0.17 in the selected 97 pairs. The largest within-pair standardized covariate difference is below the 0.75-SD caliper by construction. Balance does not establish causal comparability; unmeasured conditions remain.

## 4. Longer-horizon limitation

For a 180-minute outcome purge:
- 204 rejection events remain after non-overlap selection.
- 6,140 candidate controls exist before event-window purge.
- **Zero** candidate controls remain after excluding any control whose 180-minute forward window overlaps a rejection-event forward window.
- Therefore no 180-minute matched pairs can be constructed under the same-date design.

Do not relax this after seeing outcomes. The 30-minute matched cohort supports the preregistered primary 5m/15m/30m forward comparison only. The 180-minute barrier/dynamic-exit work must be reported as event-only or separately redesigned and preregistered; it cannot be described as matched-control evidence under this design.

## 5. Important caveats and next action

- This is a control-pool and matching-feasibility audit, not a market-outcome analysis.
- Spread and depth matching covariates come from the last completed 5m panel row. The second-level L2 windows still need extraction for both matched events and controls.
- The greedy 1:1 matcher is not a globally optimal assignment algorithm; attrition and balance are explicit. A sensitivity/alternative matcher can be evaluated before outcomes are read, but the selected primary sample must then be frozen.
- Hourly OI/positioning is not used in matching because coverage is partial and the base question is displayed liquidity/flow.
- October 21–31 is not a pristine holdout. November remains frozen.

**Next:** extract event/control L2 windows for the 97 matched pairs across their 30 dates; then add source-0 trade timing in a single monthly pass. Only after source and sample QA passes should forward outcomes be opened. No edge or strategy is promoted.
