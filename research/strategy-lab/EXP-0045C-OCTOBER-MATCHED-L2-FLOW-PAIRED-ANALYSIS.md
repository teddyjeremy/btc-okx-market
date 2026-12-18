# EXP-0045C — October matched L2 / source-0 flow comparison

**Status:** matched-window extraction and first paired analysis complete; exploratory only, no strategy promotion.  
**Discovery window:** October 2026 only.  
**Validation:** November remains frozen and unused.  
**Parents:** EXP-0043/0044 rejection catalogue and barriers; EXP-0045C control-pool design and audit.

## 1. Question

Do near-touch displayed-liquidity changes, source-0 aggressive trade flow and quote movement around frozen rejection events differ from comparable non-event periods after matching only on pre-signal conditions?

The analysis uses the frozen 97-pair 30-minute matched sample, not timestamp coincidence. Each event is paired to its actual unique control using `matches_primary_30m.csv` from control-pool artifact 17148796742.

## 2. Inputs and integrity

- Control-pool workflow: [50124370194](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50124370194), artifact **17148796742**.
- Three-shard L2 extraction: [50125009312](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50125009312), artifacts **17156696596**, **17157259324**, **17153438347**.
- One-pass source-0 trade/book matcher: [50229381180](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50229381180), artifact **17195739638**.
- Matcher artifact SHA-256: `8db4f8bbb84976a456007a13e97fafe6d28f5ee9550e44b8a23c156545a0472d`.
- Monthly raw trade rows scanned: **72,065,031**; invalid/non-millisecond timestamps: **0**.
- Selected-window source-0 trades: **409,538**; source-1/RPI rows excluded: **818**; invalid selected trade values: **0**.
- L2 live-update rows loaded: **6,768,639**.
- All **194** sample IDs appear in both book and trade outputs: 97 events + 97 controls.
- Pair manifest: 55 high-rejection shorts and 42 low-rejection longs, 97 unique event/control pairs across 30 October dates. Controls are not at the same timestamps as events; they are the exact paired IDs from the frozen manifest.
- All three extraction shards report 30 represented dates (Oct19 has no matched samples), 86,400 raw L2 messages/day, 96 snapshots + 86,304 updates/day, zero out-of-order timestamps and zero invalid midpoint window messages.

## 3. Measurement conventions

- Only live book updates are counted as adds/reductions; snapshot resets initialise the book and are excluded.
- Order-book quantities remain in **native contract units**. They are not labelled BTC or USD notional.
- Near-touch features aggregate the 0–1, 1–2 and 2–5 bp distance bands from contemporaneous midpoint.
- Aggressive buys are mapped to the ask side and aggressive sells to the bid side. For high-rejection shorts, sell-side flow is directionally favourable; for low-rejection longs, buy-side flow is favourable.
- Depth-normalised trade quantities use the corresponding pre-window side depth. Gross book churn is (adds + reductions) divided by total starting 0–5 bp bid+ask depth. Net book change is (adds − reductions) divided by that same total starting depth.
- Primary combined window is 5–30 seconds. The 1–5, 6–15, 16–30 and 31–60 second windows are secondary, disjoint diagnostics. The 5–30 primary window overlaps its 6–15 and 16–30 components and must not be added to them.
- Pair differences are event minus its matched control. Inference resamples whole UTC dates; the cluster sign-flip test preserves within-date dependence. Percentile intervals use 1,000 date-cluster bootstrap draws; Monte Carlo cluster sign-flip p-values use 5,000 draws. Benjamini–Hochberg correction covers all 105 comparisons (7 metrics × 5 windows × 3 cohorts). These finite Monte Carlo settings make the p/q values exploratory rather than definitive.

## 4. Primary 5–30 second paired results

| Cohort | Metric | Event mean | Control mean | Paired difference | 95% date-cluster interval | BH q (105 tests) |
|---|---:|---:|---:|---:|---:|---:|
| All 97 pairs | Directional source-0 trade imbalance | 0.165 | -0.021 | +0.186 | [+0.029, +0.346] | 0.160 |
| All 97 pairs | Gross book churn / starting depth | 6.514 | 5.408 | +1.105 | [+0.490, +1.780] | 0.054 |
| All 97 pairs | Average midpoint move (bps) | +0.520 | +0.540 | -0.020 | [-0.846, +0.807] | 0.965 |
| High-rejection shorts (55) | Directional source-0 trade imbalance | 0.141 | -0.083 | +0.224 | [+0.018, +0.421] | 0.172 |
| High-rejection shorts (55) | Gross book churn / starting depth | 6.042 | 4.922 | +1.120 | [+0.280, +2.018] | 0.146 |
| High-rejection shorts (55) | Average midpoint move (bps) | -1.220 | +0.643 | -1.863 | [-2.802, -0.940] | 0.052 |
| Low-rejection longs (42) | Directional source-0 trade imbalance | 0.196 | 0.059 | +0.137 | [-0.050, +0.347] | 0.411 |
| Low-rejection longs (42) | Gross book churn / starting depth | 7.132 | 6.045 | +1.087 | [+0.092, +2.288] | 0.172 |
| Low-rejection longs (42) | Average midpoint move (bps) | +2.798 | +0.404 | +2.394 | [+0.919, +3.929] | 0.054 |

The churn measure is cumulative gross displayed changes relative to starting depth over the full 5–30 second window. Values above 1 are possible because the same displayed depth can be repeatedly added, reduced or repriced during the window. It is not a one-time depletion fraction or a cancellation rate.

## 5. Timing and secondary-window observations

- Combined directional source-0 imbalance difference is strongest in 6–15 seconds: **+0.229**, 95% date-cluster interval **[+0.100, +0.358]**, BH q **0.054**. It weakens in 16–30 seconds and is not positive in 31–60 seconds.
- Combined gross churn/depth differences are positive in 6–15 seconds (**+0.542**, q **0.075**) and 16–30 seconds (**+0.491**, q **0.055**). The primary 5–30 estimate is +1.105, q 0.054.
- For high-rejection shorts, directional trade imbalance is elevated in 6–15 seconds (+0.369; q 0.052) but the 16–30 estimate is smaller and uncertain. The full 5–30 estimate is +0.224 (q 0.172).
- For low-rejection longs, 5–30 directional trade imbalance is not distinguishable from controls after date clustering and multiplicity correction.
- Of all 105 comparisons, one passed BH q<0.05: high-rejection short average midpoint movement in 16–30 seconds (event-control **−1.990 bps**, 95% interval **[−2.872, −1.212]**, q **0.021**). This is a post-signal price-drift description, not an order-book mechanism or executable return. It is closely related to the event's directional definition and is not promoted as an independent trading discovery.
- No book-churn or trade-flow feature passed BH q<0.05 across the 105 comparisons.

## 6. What the order-book/trade timing data do and do not say

Across the disjoint secondary-window timing groups in the matcher metadata:
- `book_update_before_trade`: 29,419 groups, 14,026,553.70 native units of gross reductions.
- `trade_before_book_update`: 68 groups, 34,199.17 native units.
- `interleaved_or_same_second_ambiguous`: 349 groups, 319,720.67 native units.
- `no_same_second_side_band_trade`: 202,440 groups, 318,386,945.99 native units.

These are side-and-distance-band/second groups, not exact-price or exact-millisecond matches. A book update before a trade is not proof the update was a cancellation caused by a participant anticipating that trade. A reduction without a same-second trade in the same side/band is ambiguous: it can reflect repricing, a quote moving across a band, order execution not represented in the matched band, cancellation, feed aggregation or other book-state transitions. Same-second overlap is not causal evidence.

This stage does **not** estimate cancellation rates, queue position, iceberg replenishment, participant identity, market-maker intent or inventory. A bounded Oct7 exact-price/exact-millisecond pilot is now complete (5 matched reduction groups; see Section 10); full-month exact-price/exact-millisecond matching remains deferred. RPI/source-1 prints are excluded from the source-0 match and should be treated as a separate stream, not silently combined.

## 7. Interpretation: what we learned about the participants

The strongest defensible description is that rejection periods are accompanied by more rapid two-sided displayed-liquidity turnover and, in some windows, more directionally aligned aggressive trading than comparable non-event periods. The pattern is not a simple static sell wall, a clean bid withdrawal, or evidence that a named institution is manipulating price.

The high-rejection short cohort shows the clearest 6–15 second directional flow contrast. But the signal is not stable enough across windows/cohorts to call it a robust lead indicator: it does not survive the full 105-test BH correction. The long comparator is weaker for directional flow. Gross churn is elevated, but repeated book turnover alone cannot tell us whether displayed liquidity is being cancelled, executed, repriced or replenished.

The only multiplicity-adjusted result is short-side midpoint drift in 16–30 seconds. Because this is a conditional event outcome, it does not show that observing churn or trade pressure would have predicted the move before entry. No strategy rule is promoted.

## 8. Limitations and next tests

1. **No executable replay yet.** These are event-window features and midpoint/quote diagnostics, not simulated fills. There is no queue priority, latency, partial-fill, market-impact or fee-tier model in this comparison.
2. **Side-band matching only.** The matcher aggregates same-side distance bands and seconds; it does not establish exact price-level or exact-millisecond trade/book ordering.
3. **Native units.** Quantity ratios are relative to the same sample's starting native depth; no unsupported BTC conversion is made.
4. **Matched horizon is 30 minutes.** The 180-minute same-date control design has zero surviving controls after overlap purge. Do not extend these matched claims to 3 hours.
5. **Sample is selective.** Only 97/1,099 feature-complete rejection events could be retained after non-overlap and matching rules. Results apply to this matched subset, not all October events.
6. **No pristine holdout.** October 21–31 is not an untouched validation set because previous research examined October-wide data. November remains frozen.
7. **Multiple testing.** No book/trade feature survives BH q<0.05. Near-threshold results are hypothesis generators only.

Next: validate exact-price/exact-millisecond event matching on a bounded subset; calculate replenishment candidates only after verified same-price reductions and strict sequence ordering; then build an event-time executable replay with realistic bid/ask, depth sweep, partial fills, latency and fee sensitivities. Keep dynamic structural invalidation/target/trailing ablations on identical cohorts. Do not use fixed time exits as a substitute for a strategy. No candidate should be promoted until it is positive after realistic costs and survives date-cluster/multiple-testing controls. October remains discovery only; November stays frozen.

## 9. Decision

**No strategy promotion. No cancellation-rate claim. No replenishment proof. No institution/market-maker attribution.** EXP-0045C has progressed from one-day descriptive observations to a month-wide, paired event/control L2 and source-0 feature comparison, but the measured book/trade differences are not yet sufficiently robust or executable to support a trading rule.


## 10. Bounded exact-price/exact-millisecond pilot (Oct7 only)

A follow-on audit joined the raw Oct7 L2 update rows to the selected source-0 trades using exact sample ID, exchange millisecond timestamp, side and price. This is a deliberately strict cross-feed equality test; it does not create a shared sequence number across the L2 and trade feeds.

- Scope: 42 Oct7 event timestamps and their 42 matched controls (84 sample IDs total).
- Raw L2 reduction groups after collapsing duplicate same-sample/timestamp/side/price updates: **126,369**; gross reduction quantity **12,840,058.71 native units**.
- Exact same-ms, same-price, same-side matches: **5 reduction groups** (3 control/high-rejection, 1 high-rejection event, 1 low-rejection event).
- The overlap quantity `min(book reduction, same-ms trade quantity)` totals **14.42 native units**, or **0.000112%** of the gross reduction quantity in these windows.
- This is too sparse to support a cancellation-rate estimate or broad event attribution. Same-millisecond ordering is still ambiguous because the feeds have no shared cross-feed sequence number. It may also reflect timestamp precision/aggregation differences rather than an absence of trade-related reductions.

A separate nearest same-price/side ±1s diagnostic finds more temporal coincidences, but that wider window is not exact matching and can include unrelated executions. It is not promoted as causal evidence. Full-month exact-price/exact-ms analysis and trade-linked replenishment tests remain pending; see Section 11 and the separate book-only restoration pilot. This pilot reinforces the rule: unmatched or non-exact reductions remain ambiguous, not cancellations.


## 11. Pre-signal same-price depth-restoration pilot

A book-only restoration diagnostic was run on the same frozen 97 matched pairs (55 high-rejection shorts, 42 low-rejection longs) across30 dates. It identifies live 0–1bp reductions 30–5 seconds before the signal close, then follows all subsequent updates at the same sample/side/price through the close for up to5 seconds, even if the level moves outside1bp. Restoration requires a later-millisecond same-price update to reach the pre-reduction quantity; near-touch restoration additionally requires the price to remain within1bp at that update. Subsequent reductions before restoration/5s expiry are one episode. This is a book-only restoration proxy, not verified trade-triggered replenishment.

80,275 episodes were measured across194 samples. Date-cluster bootstrap/sign-flip inference and BH correction covered16 side/cohort/definition/horizon comparisons. For high-rejection shorts, bid-side same-price restoration was lower than controls by2.62pp within1s (95% CI -4.47 to -1.00pp; q=.0176) and5.20pp within5s (CI -8.38 to -2.30pp; q=.0120). Bid-side near-touch restoration was lower by2.76pp (q=.0120) and4.85pp (q=.0208). For low-rejection longs, ask-side near-touch restoration at5s was lower by5.97pp (CI -10.07 to -1.65pp; q=.0432); same-price restoration at5s was -4.78pp but did not survive BH (q=.0705). Opposite-side comparisons were not robust.

Only5/80,275 episodes had exact same-ms/price/side source-0 trade coincidences. Therefore the result cannot be described as trade-driven replenishment, cancellation or market-maker withdrawal. Near-touch differences can partly reflect midpoint movement. The result is conditional on known rejection events and is not a forward-return or executable edge. Full details, reproducible code and validation tests: `EXP-0045C-PRESIGNAL-DEPTH-RESTORATION-PILOT.md` and `scripts/analyze_exp0045c_presignal_replenishment.py`. No strategy promotion; October discovery only; November remains frozen.
