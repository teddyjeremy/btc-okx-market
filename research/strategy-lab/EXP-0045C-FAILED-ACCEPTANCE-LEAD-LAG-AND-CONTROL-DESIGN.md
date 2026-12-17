# EXP-0045C — Failed-acceptance lead/lag and matched-control design

**Status:** design frozen; pre-signal control pool generated; L2 outcome-window extraction pending.  
**Discovery window:** October 2026 only.  
**Validation:** November remains frozen.  
**Parent:** EXP-0043/0044 rejection events; EXP-0045A/B October 7 diagnostics.

## 1. Question

Does a measurable change in displayed liquidity and aggressive flow occur *before* a completed 5-minute upside rejection, and does that footprint distinguish rejection events from otherwise comparable non-event periods?

The October 7 pilot showed a descriptive pre-event pattern in the high-rejection-short cohort: within 0–5 bps of midpoint, ask additions exceeded reductions while bid reductions exceeded additions. That result used only 18 short events on one date, raw native quantity, and no controls. It is a hypothesis generator, not an edge.

## 2. Frozen event and control units

- Positive events: EXP-0043 12-bar high-rejection shorts, unchanged.
- Directional comparator: EXP-0043 12-bar low-rejection longs, unchanged.
- Primary controls: non-event completed 5-minute bars sampled from the same UTC date and session. A control must not satisfy either rejection definition and must not overlap any event's forward outcome window.
- Match controls using only pre-signal conditions measured strictly before the signal bar begins: UTC hour/session, trailing 30m realised volatility, prior completed 12-bar range width, prior completed 5m signed taker-flow imbalance, and spread/top-of-book/0–5bp depth measured in a pre-event window ending before the signal bar. Use nearest-neighbour matching with calipers fixed before outcomes are read; report unmatched events and covariate balance. Do not match on the signal bar's close location, sweep/rejection geometry, signal-bar flow, post-close features, or any variable that defines the event. Those are candidate explanatory features and must remain unconditioned.
- A control timestamp may be used once in the primary analysis. If a suitable match cannot be found, discard the event from the matched analysis and report the attrition.

## 3. Pre-signal windows and features

Use exchange-event-time L2 state, valid bid/ask, and source-0 trades only. Snapshot resets initialise state and are never counted as live adds/reductions. Do not forward-fill through missing or stale quote intervals. Calculate features over disjoint pre-signal windows ending strictly before the decision close: 1–5s, 5–15s, 15–30s, and 30–60s. The primary window is 5–30s; the others are secondary diagnostics.

For each side and distance band (0–1, 1–2, 2–5, 5–10 bps from contemporaneous midpoint), calculate:

1. **Depth-normalised net displayed change:** (adds − reductions) / starting displayed depth, with raw native-unit totals retained for audit.
2. **Gross churn:** (adds + reductions) / starting displayed depth. High churn alone is not interpreted as cancellation or replenishment.
3. **Depth persistence:** fraction of sampled seconds with the same-side near-touch depth below its pre-window baseline.
4. **Quote retreat:** best-quote distance from the pre-window midpoint, quote age, and spread change.
5. **Trade pressure:** signed source-0 aggressive volume divided by starting near-touch depth; keep trade volume separate from book changes. Calculate both the strictly pre-signal-bar baseline and the signal-bar/lead-lag response; do not use signal-bar flow to match controls.
6. **Trade/book timing:** same-price, same-side reductions strictly before, same millisecond as, or strictly after source-0 trades. Same-millisecond overlap remains ambiguous and is not assigned a causal label.
7. **Replenishment candidate:** after a verified trade-related reduction, measure same-price/same-side additions within 1s/5s and whether displayed depth returns to its pre-depletion level. Call this a *candidate replenishment footprint*, not proof of an iceberg or participant identity.

Use relative depth normalisation because native order-book quantities cannot safely be compared across price levels, dates or instruments without verified contract conversion. Report the denominator and suppress ratios when starting depth is zero or invalid.

## 4. Primary hypotheses and falsification

For high-rejection shorts, the directional hypothesis is:
- ask-side depth-normalised net change is positive (net displayed build);
- bid-side depth-normalised net change is negative (net displayed depletion);
- aggressive buy pressure makes less upward price progress per unit of flow than in matched controls (absorption/failed progress proxy).

This is not assumed true. The hypothesis fails if the sign is absent, appears only after the signal, is not different from matched controls, or is unstable across dates. Also test the symmetric pattern around low-rejection longs rather than presuming the long cohort is a valid edge.

Measure price progress per unit of signed aggressive flow using a predeclared denominator floor and report the raw components; do not rely on a ratio when flow is near zero. A stall can reflect low participation, quote changes or feed aggregation, not necessarily absorption.

## 5. Outcomes and inference

- Primary outcome: matched difference in 5m/15m/30m forward signed midpoint return after the completed signal, with executable replay deferred until full-month L2 reconstruction is available. Matching uses pre-signal-bar covariates only; event-bar rejection geometry, event-bar flow and pre-close lead/lag book changes are tested as exposures, not matching variables.
- Secondary outcomes: target-first/stop-first incidence under the already frozen EXP-0044 2R/2R barrier definition; these remain midpoint diagnostics and inherit its path limitations.
- Purge overlapping event and control forward windows. Use date-cluster bootstrap; report date-level effects and effective independent dates.
- Correct the predeclared family of feature × window × outcome tests using Benjamini–Hochberg at 5%. Report all tested comparisons, not only significant rows.
- Report sensitivity to matching calipers, event attrition, missing/stale quotes, and dates with OI/positioning coverage. Hourly OI/positioning is available only from Oct13; join with conservative lag and never backfill.
- Separate October 1–20 from October 21–31 descriptively, but do not call the latter a pristine holdout because prior research has already examined October-wide results.

## 6. Data readiness and blocker

EXP-0045B's source data cover October 7 only: 86,400 valid one-second states and 30,035,438 live-update price-level rows. It is not a month-wide sample. The current tool connection has no workflow-dispatch operation, and the current analysis runtime does not have the previously downloaded local artifacts mounted. Therefore no October-wide matched-control statistics are claimed here.

Before running EXP-0045C, extend the validated EXP-0041C staged L2 pipeline across the October dates required by the frozen EXP-0043 event catalogue. Validate daily snapshot/update counts, event sequence continuity, quote validity, and source-0 trade matching. Run Oct7 as a regression fixture and confirm exact reproduction of EXP-0045A/B before expanding.

## 7. Decision

**No strategy promotion and no participant attribution.** EXP-0045C has a completed one-day L2 regression and a pre-signal 30m matched-control sample, but no matched L2 feature or forward-outcome analysis yet. The 180m same-date control design is infeasible under the observed event density. November remains untouched for later independent validation.
