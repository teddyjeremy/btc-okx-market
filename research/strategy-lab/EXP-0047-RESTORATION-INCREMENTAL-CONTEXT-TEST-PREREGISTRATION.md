# EXP-0047 — Does restoration add information beyond pre-signal market context?

**Status:** preregistered; first execution audited and corrected rerun underway  
**Discovery:** October 2026 only  
**Validation:** November remains sealed  
**Parent:** EXP-0045C full-catalogue and matched-control restoration work  
**Objective:** test whether the already-measured pre-signal displayed-book restoration features explain outcome variation after controlling for volatility, spread, depth, flow and event geometry. This is a conditional-information test, not a causal claim or trading strategy.

## 1. Prior work to reuse — do not repeat

The following are completed and are inputs, not new work:
- Frozen EXP-0043 catalogue: 539 high-rejection shorts + 572 low-rejection longs (1,111 total).
- Full-catalogue L2 extraction and restoration features: EXP-0045C full-catalogue analysis, 1,107 events with eligible directional restoration features.
- Frozen EXP-0044 2R/2R first-passage outcomes at 30m/60m/120m/180m.
- Pre-signal matched-control pool: 97 pairs (55 shorts, 42 longs), across 30 dates.
- Matched event/control L2 and source-0 flow extraction, plus 80,275 depletion-episode restoration pilot.
- Existing matched-control result: high-rejection short bid-side restoration deficit; low-rejection long ask-side near-touch restoration deficit. Exact same-ms/source-0 trade linkage only 5/80,275 episodes.
- Existing full-catalogue univariate study: 64 tests, 15 BH q<.05 excursion/resolution associations; none for target-first conditional on resolution.

Do not rerun these merely to create another experiment ID. EXP-0046 was corrected before execution because its initial draft duplicated this work.

## 2. Primary hypothesis and estimand

For each event family separately, does the directional restoration feature contribute incremental explanatory/predictive information for subsequent path outcomes after adjustment for strictly pre-signal market context and frozen event geometry?

Primary features:
1. Directional same-price restoration share within five seconds.
2. Directional near-touch restoration share within five seconds.

Primary outcomes:
- Direction-adjusted MFE and MAE at 30m and 60m.
- 2R/2R barrier resolution and target-first conditional on resolution at 30m and 60m.

120m and 180m are secondary because forward coverage and overlapping path dependence become more restrictive.

The target-first conditional estimand must always be shown beside barrier-resolution probability and the unconditional target-first / stop-first / neither proportions. Never report conditional target-first alone.

## 3. Frozen covariates and temporal rules

Use the last completed 5m panel observation strictly before the signal bar begins. Reuse the exact pre-signal timestamp convention from `scripts/audit_exp0045c_control_pool.py`; add unit tests proving no signal-bar or later values enter.

Base covariates:
- trailing 30m realized volatility;
- prior completed 12-bar range width;
- prior completed 5m signed-flow imbalance;
- spread;
- log bid and ask top-of-book depth;
- log bid and ask depth within 5 bps.

Add pre-signal event geometry available at the decision time only: distance to prior range extremes, prior trend/return state, and the pre-signal rejection context already defined in the frozen event catalogue. Do not use signal-bar close/return/volume/flow, post-signal book changes, restoration denominators, or any forward outcome as a predictor other than the restoration feature being tested.

OI, account long/short, top-trader account/position ratios and taker-volume context are secondary only. Use them only when their exchange timestamp is strictly no later than the signal cutoff and coverage is actually present. Hourly OI/taker-volume begins 13 Oct 15:00 UTC; account/top-trader ratios begin 13 Oct 16:00 UTC. Report a separate complete-case sample and its date coverage. Never fill early October or carry values through missing intervals.

## 4. Analysis design

- Freeze code, feature list, outcome list, thresholds, seeds and sample filters before outcome model fitting.
- Keep the two event families separate for primary inference; pooled results are secondary and must include family interaction.
- Baseline model: pre-signal context + frozen event-geometry covariates.
- Nested model: baseline + one restoration feature. Test each restoration definition separately; do not select whichever looks best after seeing outcomes.
- Use continuous features as primary; no median split, threshold search or quantile mining.
- For continuous MFE/MAE outcomes, report standardized coefficient / partial rank association and out-of-date predictive error change.
- For barrier outcomes, report probability calibration and log-loss/Brier change; do not optimize a threshold on October.
- Use leave-one-UTC-date-out or purged contiguous-date folds. All event observations on a date stay together. Forward windows crossing fold boundaries must be purged from training when they overlap held-out outcome windows.
- Cluster uncertainty by UTC date, not by event row. Report number of contributing dates for every result.
- Apply Benjamini–Hochberg correction across the complete preregistered primary family: 2 event families × 2 restoration features × 2 primary horizons × (MFE, MAE, resolution, conditional target-first). Preserve and publish every test.
- Report baseline vs nested model with and without each context block to identify whether restoration is merely proxying volatility, spread, depth or flow.
- Include a matched-subset sensitivity using the 97 event pairs only as a robustness check; it is not a new control construction and must not be described as representative of all 1,111 events.

## 5. Data integrity gates

1. Reconcile 1,111 frozen event IDs, 1,107 eligible restoration features, 4 missing restoration features (not zero), and all horizon-specific outcome coverage.
2. Verify one-to-one feature joins by event ID / event second / family. Reject ambiguous duplicate joins.
3. Verify all covariates are available strictly before the signal bar begins.
4. Publish missingness by feature, date, event family and partial-coverage component.
5. Verify the date-fold purge prevents overlapping forward windows from crossing train/test boundaries.
6. Run deterministic reruns and compare output hashes.

Any failed gate blocks interpretation.

## 6. Decision criteria

Restoration is an incremental candidate only if:
- its nested model improves out-of-date predictive performance over the context-only baseline;
- date-cluster confidence intervals exclude no improvement;
- the result survives the complete BH correction;
- the direction and effect are not driven by a few dates or one event family;
- target-first improvement is not merely an artefact of increased barrier resolution;
- results remain directionally consistent in the 97-pair matched-subset sensitivity.

Even if these conditions pass, no trading rule is promoted. The next stage must be a frozen event-time executable replay with bid/ask fills, depth sweeps, partial fills, conservative latency, actual fee-tier sensitivity, funding and dynamic structural invalidation/trailing exits.

## 7. Limits and prohibited claims

Aggregated L2 does not identify order owners or prove cancellation, replenishment by the same participant, hidden liquidity, institutional activity, market-maker intent, stop placement or manipulation. Restoration may be a proxy for activity, volatility or price migration.

October is discovery data only. November must remain unused until the full model, feature definitions and decision criteria are frozen. No claim of a >3:1 win/loss ratio or live-ready strategy is permitted from this experiment.


## Execution audit addendum — corrected run and remaining gates (2026-12-19)

The first run [50464029905](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50464029905) had the resolution-sample bug described in the earlier audit note. The corrected run [50464485830](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50464485830) now includes target_first, stop_first and neither in the resolution sample, and only target_first/stop_first in the conditional target-first sample. All32 primary comparisons were emitted.

Four BH q<.05 results occur only for high-rejection-short barrier resolution: same-price restoration at30m/60m and near-touch restoration at30m/60m. No target-first-conditional result survives BH, and MFE/MAE predictive error is not improved. This is not a directional edge.

The first corrected run was incomplete because its baseline omitted frozen event geometry and its workflow did not produce the remaining ablations, missingness matrix or deterministic hash gate. A code revision has now added ATR-scaled prior-range edge distance and direction-aligned prior 1/6/12-bar returns, all derived from the previous completed 5m panel row. It also emits the volatility/range, flow/CVD, spread/depth and event-geometry ablations, plus feature × UTC date × family missingness. The workflow performs a second full run and compares SHA-256 hashes for every output.

The revised workflow [50466923322](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50466923322) completed successfully; all six outputs were byte-identical on rerun. Three of32 primary comparisons survive BH, all for high-rejection-short barrier resolution. None predicts target-first conditional on resolution, and none improves MFE/MAE predictive error. Full numerical report: `EXP-0047-REVISED-RUN-50466923322.md`.

The 97-pair matched-subset sensitivity remains outstanding. Its frozen pair mapping is in artifact17148796742 from workflow50124370194 and must be reused without rebuilding or reselecting controls. Keep EXP-0047 open until this sensitivity and the remaining geometry audit are complete. Full first-run audit: `EXP-0047-FIRST-CORRECTED-RUN-AUDIT.md`.


## Second implementation revision — exact range geometry and matched subset (2026-12-19)

The first revised run used ATR-scaled range-position proxies for distance to the prior range edge. To meet the preregistered geometry requirement more directly, the panel builder now also emits rolling 12-bar range width in basis points. EXP-0047 derives prior-edge distance as prior range position × prior range width, strictly from the last completed 5m bar. Prior 1/6/12-bar returns remain direction-aligned context features. No signal-bar rejection magnitude is used as a predictor.

The workflow now downloads the frozen 97-pair manifest from workflow50124370194 / artifact17148796742, selects the 97 already-matched event rows from the full-catalogue restoration feature file, and runs a separate matched-event sensitivity. Lower sample and training thresholds are explicitly used for this 97-event diagnostic; its results must not be treated as equivalent in strength to the full-catalogue model. Controls are not rebuilt or reselected.

Workflow [50467472206](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50467472206) was running when this addendum was written. EXP-0047 remains open until full and matched-subset outputs, missingness, and deterministic rerun hashes are audited.


## Final closure — 2026-12-19

EXP-0047 is closed as **COMPLETE — diagnostic / no promotion**. Final run [50467778257](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50467778257) includes exact prior 12-bar range width/edge distances, prior returns, the 64 secondary context-block ablations, feature/date/family missingness, and the frozen 97-pair matched-event sensitivity. The full-catalogue model has three BH-significant high-rejection-short barrier-resolution associations but no target-first-conditional or MFE/MAE predictive improvement. The 97-event matched subset has zero BH-significant comparisons. Both analyses passed byte-identical deterministic reruns. See `EXP-0047-FINAL-DIAGNOSTIC-50467778257.md`.

No directional restoration edge is promoted. No executable replay is authorized by this experiment alone. The next research task is the multi-date EXP-0041C source-0 trade / L2 temporal-order measurement.
