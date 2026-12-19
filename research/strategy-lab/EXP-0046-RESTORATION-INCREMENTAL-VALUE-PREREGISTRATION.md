# EXP-0046 — Restoration incremental-value matched-control study (preregistration)

**Status:** design frozen; not yet run  
**Discovery window:** October 2026 only  
**Parent evidence:** EXP-0045C full-catalogue restoration analysis  
**Purpose:** determine whether displayed-book restoration contributes information beyond ordinary market activity, volatility, spread, depth, flow and event geometry. This is not a strategy test and must not be described as an edge until an executable replay passes.

## 1. Why this experiment is necessary

EXP-0045C found corrected associations between directional same-price restoration and later MFE/MAE / barrier resolution in the 1,111-event rejection catalogue. It did not find a corrected association with target-first conditional on resolution. Because that analysis had no matched non-event controls, restoration may simply be a proxy for volatility, activity, depth or the shape of the event itself.

The 97-pair EXP-0045C pilot is too small to settle the question. This experiment must compare event and non-event observations under comparable pre-signal conditions and calculate the same restoration features on both groups.

## 2. Frozen populations

- Event catalogue: the frozen EXP-0043 October catalogue, 539 high-rejection short events and 572 low-rejection long events (1,111 total).
- Event restoration features: use the frozen EXP-0045C definitions and extraction window; do not change thresholds after inspecting outcomes.
- Candidate controls: eligible 5-minute timestamps from October 2026 that are not in the frozen event catalogue and are not within the exclusion radius of any event or selected control.
- Exclude October 31 timestamps whose full forward horizon is unavailable for the relevant horizon. Do not impute missing outcomes.
- Treat OI and positioning as unavailable before their documented hourly coverage begins (OI from 13 October 15:00 UTC; account/position ratios from 13 October 16:00 UTC). Do not forward-fill across missing coverage or use these features to match earlier events.

## 3. Matching protocol

Matching is performed before any forward outcome is joined or read.

1. Match separately within event family (high-rejection short and low-rejection long), UTC date and a frozen UTC 6-hour session bucket.
2. Use only information completed strictly before the signal 5-minute bar begins. No signal-bar, post-signal, restoration, or forward-path variable may enter the match.
3. Pre-signal covariates: trailing realized volatility at 5m/15m/1h; absolute and signed returns over the same windows; quoted spread; best bid/ask depth and depth imbalance; 1m and 5m traded volume; signed trade flow / CVD proxy; trade count; distance to recent range extremes; prior 5m range and event-independent trend state. Use OI/positioning only when the observation is actually available and its timestamp is no later than the cutoff.
4. Standardize covariates using training/event-independent October distribution statistics frozen before outcome analysis. Report standardized mean differences (SMD); require absolute SMD <0.10 for every primary covariate, with <0.05 as preferred.
5. Select up to two controls per event by greedy minimum standardized Euclidean distance, with a 0.75 global-SD caliper. No control reuse. If support is insufficient, retain fewer controls and report the unmatched event; do not relax the caliper post hoc.
6. Purge event and control timestamps so their forward outcome windows do not overlap. For the 30m/60m primary analyses require non-overlap across all selected timestamps. Treat 120m/180m as secondary and report support loss rather than forcing matches.
7. Controls must be drawn from the same side/directional context as the corresponding event family, but cannot be selected using future direction or future price response.

## 4. L2 restoration measurement

Extract the same 5,000-level L2 archive windows for matched controls as for events. Apply identical snapshot reset, update ordering, price-level identity, side, near-touch and depletion-episode rules. The feature code must be shared between event and control extraction; separate implementations are prohibited.

Primary feature: directional same-price restoration share within five seconds. Secondary feature: directional near-touch restoration share within five seconds. A control receives missing, not zero, if it has no eligible depletion episode. Also report the denominator (eligible depletion episodes) and coverage for every cohort.

The current full-catalogue L2 extraction covers 1,111 event windows only. Control L2 windows are additional work and must be extracted from October daily archives; do not infer control restoration from event files or substitute the event-level average.

## 5. Outcomes and estimands

Primary horizons: 30m and 60m. Secondary: 120m and 180m where matched non-overlapping support remains adequate.

Report separately:
- direction-adjusted MFE and MAE;
- 2R target-first, stop-first and neither (with 2R/2R barriers);
- barrier resolution probability;
- conditional target-first among resolved paths;
- restoration feature's within-event and within-control association with each outcome;
- paired event-minus-control differences and incremental predictive value of restoration after the pre-signal covariates.

The primary question is not whether events outperform controls in isolation. It is whether restoration explains outcome variation after pre-signal context and event geometry are controlled. Compare a baseline model (pre-signal context + frozen event-family label/geometry) with a nested model adding restoration. Use date-clustered inference and report effect sizes, confidence intervals, calibration and out-of-date robustness. No random row-level split.

## 6. Multiplicity and robustness

Freeze the primary family before outcome join: two event families × two primary horizons × (MFE, MAE, barrier resolution, conditional target-first) × two restoration definitions. Apply Benjamini–Hochberg correction across the complete declared family. Report all tests, not only significant ones.

Use UTC date as the clustering unit. Bootstrap dates, not individual event rows. Repeat sensitivity checks at calipers 0.5 and 1.0 only as labelled secondary analyses; do not replace the primary result. Report results with and without the partially covered OI/positioning features so coverage changes cannot silently alter the sample.

## 7. Decision gates

- **Gate A — data integrity:** exact event/control manifests, all timestamps, archive/day coverage, snapshot resets, ordering, joins and feature denominators reconcile. Any missing control L2 extraction is explicit.
- **Gate B — match quality:** adequate common support, SMD thresholds met, no reuse, no overlapping forward windows, date support reported.
- **Gate C — incremental evidence:** restoration adds out-of-date predictive information beyond baseline context; effect survives date-cluster uncertainty and multiplicity correction; no reliance on target-first-only conditioning without also reporting barrier resolution.
- **Gate D — executable replay:** only after A–C, test actual bid/ask entry, depth sweep, partial fills, conservative latency, fee-tier sensitivity, funding and dynamic structural invalidation/trailing exits. Midpoint MFE/MAE is not execution performance.

No gate may be skipped. Failure at any gate is a documented negative/inconclusive result, not permission to tune thresholds on the same sample.

## 8. Interpretation limits

L2 updates show displayed quantity changes. They do not identify the same trader, reveal hidden orders or prove cancellation, replenishment, absorption, market-maker intent, institutional identity, stop placement or manipulation. The study can identify aggregate book-state associations only.

October is discovery data. November remains sealed for independent validation after a complete rule and analysis plan are frozen. No result from this experiment alone authorizes live trading or a claim of a >3:1 win/loss ratio.

## 9. Implementation checklist

- [ ] Audit existing EXP-0045C extraction and shared feature functions for reuse.
- [ ] Build pre-signal candidate-control manifest without loading outcomes.
- [ ] Freeze and hash event/control manifests and matching diagnostics.
- [ ] Extract matched-control L2 windows from all required October day archives.
- [ ] Run identical event/control feature extraction and integrity checks.
- [ ] Join frozen EXP-0043/0044 outcomes only after match manifest is frozen.
- [ ] Run preregistered date-clustered, multiplicity-corrected analysis.
- [ ] Publish complete report, including null results and coverage limitations.
