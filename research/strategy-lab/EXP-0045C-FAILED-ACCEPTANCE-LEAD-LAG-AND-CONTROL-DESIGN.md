# EXP-0045C — Failed-acceptance lead/lag and matched-control design

**Status:** design frozen; matched-window extraction, paired L2/source-0 comparison and pre-signal same-price depth-restoration pilot complete; full-catalogue extension and executable replay pending; no strategy promoted.  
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


## 8. October paired L2 and source-0 comparison — completed

The month-wide matched-window extraction and one-pass trade join completed:
- Extraction workflow 50125009312; trade/book matcher workflow 50229381180; matcher artifact 17195739638 (SHA-256 `8db4f8bbb84976a456007a13e97fafe6d28f5ee9550e44b8a23c156545a0472d`).
- Frozen match manifest artifact 17148796742: 97 unique pairs across 30 dates (55 high-rejection shorts, 42 low-rejection longs). The analysis joined by `match_id` / event and control sample IDs; it did not pair by timestamp.
- 72,065,031 monthly raw trade rows scanned; 409,538 selected source-0 trades; 818 source-1/RPI rows excluded; zero invalid timestamps/selected values; 6,768,639 live L2 update rows loaded; 194/194 sample IDs in both book and trade outputs.
- Primary 5–30s combined paired directional source-0 imbalance difference +0.186 (95% date-cluster interval +0.029 to +0.346; BH q=.160). Gross book churn / starting 0–5bp depth difference +1.105 (interval +0.490 to +1.780; q=.054). Neither survives BH q<.05 across 105 comparisons.
- High-rejection short directional flow difference +0.224 (q=.172); low-rejection long +0.137 (q=.411). No book-churn or trade-flow feature passed BH q<.05. One test passed: high-rejection short 16–30s average midpoint drift -1.990bps (q=.021), which is a conditional price outcome and not an independent predictor or executable return.
- Full metric tables, timing buckets and limitations are in `EXP-0045C-OCTOBER-MATCHED-L2-FLOW-PAIRED-ANALYSIS.md`.

**Interpretation:** rejection periods exhibit more two-sided displayed turnover and some directionally aligned aggressive flow than their matched controls, but the evidence is not robust enough to call this a predictive order-book edge. The matcher aggregates by side, distance band and second, not exact price/exact millisecond. Unmatched reductions are ambiguous, not cancellations. No replenishment, hidden order, participant identity or market-maker intent is established. No strategy promotion. No executable queue/latency/partial-fill/impact/fee replay yet. The 180m matched-control cohort remains unavailable. November remains frozen.

## 9. Next research gate

1. Verify exact-price/exact-millisecond sequencing on a bounded sample before using trade/book ordering language causally.
2. Define replenishment candidates only after a verified same-price, same-side reduction with strict sequence order; measure return to pre-depletion depth at 1s/5s. Keep candidate replenishment separate from proof of iceberg/participant identity.
3. Build the event-time executable replay on frozen cohorts: bid/ask entry and exit, depth sweep, partial fills, latency, fee sensitivity, and dynamic structural invalidation/target/trailing exits on identical trades. Do not use fixed time exits.
4. Require positive results after realistic costs, date-cluster inference and multiple-testing control before any strategy promotion. Keep October as discovery and November untouched for later validation.


## 10. Bounded exact-price/exact-millisecond pilot — Oct7

A strict exact join on sample ID, millisecond timestamp, side and price was run for the 42 Oct7 event timestamps and their 42 matched controls (84 sample IDs). It found 5 exact same-ms/price/side matched reduction groups among 126,369 reduction groups. The matched overlap quantity was 14.42 native units against 12,840,058.71 native units of gross reductions (0.000112%). This is not a cancellation-rate estimate. The same-millisecond event order across the two feeds is ambiguous without a shared sequence number, and sparse equality may reflect timestamp precision/aggregation differences. A wider ±1s same-price/side nearest-trade association is not exact and is not causal proof. Full-month exact matching and trade-linked replenishment candidates remain pending; the book-only same-price restoration proxy is documented in EXP-0045C-PRESIGNAL-DEPTH-RESTORATION-PILOT.md.


## 11. Pre-signal same-price depth-restoration pilot — completed

The 97-pair matched sample was analysed for book-only same-price depth restoration. Eligible starts are live reductions within0–1bp and 30–5s before the 5m close. The same sample/side/price is followed through the signal close for up to5s; all later updates at that price are included even if the price moves outside1bp. Restoration means a later-millisecond update reaches the pre-reduction quantity. Near-touch restoration additionally requires the level to remain within1bp at the restoration update. Repeated reductions before restoration/5s expiry are one depletion episode.

80,275 episodes were found across194 samples. Date-cluster bootstrap and sign-flip inference with BH correction across16 side/cohort/definition/horizon tests found high-rejection short bid-side same-price restoration deficits versus controls: -2.62pp at1s (95% CI -4.47 to -1.00pp; q=.0176) and -5.20pp at5s (CI -8.38 to -2.30pp; q=.0120). Bid near-touch restoration differences were -2.76pp (q=.0120) and -4.85pp (q=.0208). Low-rejection long ask-side near-touch restoration at5s was -5.97pp (CI -10.07 to -1.65pp; q=.0432); its same-price restoration difference at5s did not survive correction (q=.0705). Other side/cohort comparisons did not survive correction.

Only5/80,275 episodes had exact same-ms/price/side source-0 trade coincidences. This is therefore a same-price depth-restoration proxy, not verified trade-driven replenishment. It does not identify cancellations, iceberg orders, participants or market-maker intent. Near-touch restoration may also reflect midpoint movement away from a price level. The pilot is conditional on the frozen rejection cohort and is not a predictive or executable edge. Full report and CSV tables: `EXP-0045C-PRESIGNAL-DEPTH-RESTORATION-PILOT.md` and `research/strategy-lab/data/EXP-0045C-PRESIGNAL-RESTORATION-*.csv`. Validation run [50234942278](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50234942278) passed compilation and all3 regression tests.

## 12. Next gate

Extend the validated feature to the full EXP-0043 event catalogue and retain pre-signal controls. Test whether bid-side restoration deficit in high-rejection shorts and ask-side near-touch restoration deficit in low-rejection longs predict post-close signed returns, MFE/MAE and frozen EXP-0044 barriers. Only then run executable depth-aware replay with costs and dynamic structural exits. October remains discovery; November stays frozen.


## 13. Restoration feature versus first-passage outcomes — initial check

The 97 event samples were joined97/97 to EXP-0044 first-passage rows for the frozen2R target/2R stop barriers at30m/60m/120m/180m (388 event/horizon rows). Median splits on the directional-side 5s same-price and near-touch restoration rates were calculated within each event family. High-rejection shorts with low bid same-price restoration show target-first share66.7% vs59.3% at60m, but both groups are59.3% by180m; the near-touch definition does not reproduce an advantage. Low-rejection longs with low ask same-price restoration show42.1% vs26.3% at60m and42.9% vs25.0% at120m/180m, but near-touch splits are weaker (35.0% vs33.3% at60m;38.1% vs30.0% at120m/180m).

These are small post-hoc median splits with no multiplicity correction or independent holdout. The matched sample is selected (55 shorts,42 longs), and EXP-0044 is one-second midpoint threshold ordering, not executable fills. The definitions disagree, so no threshold/filter is promoted. See `EXP-0045C-PRESIGNAL-DEPTH-RESTORATION-PILOT.md` and `data/EXP-0045C-PRESIGNAL-OUTCOME-CHECK.csv`.
