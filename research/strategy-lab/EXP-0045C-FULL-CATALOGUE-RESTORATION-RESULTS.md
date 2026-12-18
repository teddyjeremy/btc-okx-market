# EXP-0045C — Full October rejection-catalogue depth restoration and outcome associations

**Status:** completed; exploratory event-only evidence; no strategy promotion  
**Extraction:** [workflow 50238062181](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50238062181)  
**Analysis:** [workflow 50254185496](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50254185496)  
**Frozen catalogue:** EXP-0043 artifact from workflow 50090643372  
**Analysis artifact:** `exp0045c-full-restoration-analysis-50238062181` (artifact 17208145622)

## 1. Question

Across the complete October 2026 rejection-event catalogue, does the displayed-book recovery behaviour on the side expected to support the rejection direction relate to subsequent price-path quality or 2R target/2R stop outcomes?

The directional side is the bid for high-rejection shorts and the ask for low-rejection longs. This is a test of a potential liquidity-state footprint, not an attempt to identify a named participant or infer intent.

## 2. Extraction and data-quality audit

The frozen catalogue contains **1,111 events**: 539 high-rejection shorts and 572 low-rejection longs, across all 31 October dates. The timestamps are unique and separated by at least 300 seconds, so the ±60-second extraction windows do not overlap.

All 31 daily 5,000-level L2 archives passed the source checks:

- 86,400 raw messages per day: 96 snapshots and 86,304 updates.
- 2,678,400 raw messages in total.
- Zero out-of-order exchange timestamps.
- Zero invalid midpoint messages in the selected windows.
- 1,111 requested windows and 1,111 unique sample timestamps.
- 52,064,259 live update rows retained in the selected windows.
- 1,340,089 baseline price-level rows and 8,856 baseline depth rows.

The extraction keeps snapshot resets separate from live add/reduce updates. The sample manifest, event IDs and daily metadata reconcile across the three shards. The independent analysis run for the exact extraction run completed successfully. Its three output CSVs have identical SHA-256 content across the repeated successful analysis run, providing a reproducibility check.

## 3. What was measured

For each sample, eligible depletion episodes begin with a displayed reduction at a price level that had positive quantity, on the relevant side, within 0–1 bp of the contemporaneous midpoint, during the 30-to-5-second pre-signal window.

A depletion episode follows that same side and exact price level. It is counted as restored if a later update reaches at least the pre-reduction quantity within one or five seconds. Near-touch restoration additionally requires the price level to remain within 1 bp of the contemporaneous midpoint at the restoring update. Repeated reductions before recovery/expiry are collapsed into one episode.

The two event-level features tested were:
- **Directional same-price restoration:** share of eligible directional-side depletion episodes restored at the same price within five seconds.
- **Directional near-touch restoration:** share restored within five seconds while the level remains within 1 bp.

These are displayed-book state proxies. They are not direct observations of a new trader placing a replenishment order, a cancellation, queue priority, hidden liquidity or a market-maker action.

The event features were joined to frozen EXP-0043 direction-adjusted MFE/MAE and EXP-0044 first-passage results at 2R target / 2R stop for 30m, 60m, 120m and 180m. MFE/MAE are based on midpoint price paths, not simulated executable fills.

## 4. Coverage

| Cohort | Frozen events | Events with directional restoration feature |
|---|---:|---:|
| High-rejection shorts | 539 | 538 |
| Low-rejection longs | 572 | 569 |
| **Total** | **1,111** | **1,107** |

Four events had no eligible directional-side depletion episode and remain missing for restoration analysis; they were not filled with zero.

The 2R/2R outcome join contains 4,438 event-horizon rows. Outcome coverage is 1,110 events at 30m, 1,110 at 60m, 1,109 at 120m and 1,108 at 180m. The small reduction at longer horizons reflects unavailable forward path coverage, not a zero return.

## 5. Main findings

### 5.1 Restoration levels are similar across the two event families

Mean directional same-price restoration within five seconds was 28.48% for high-rejection shorts and 28.26% for low-rejection longs. Mean directional near-touch restoration was 23.42% and 20.42%, respectively. These are averages across eligible depletion episodes within each event, then summarized across events; they are not percentages of all book updates.

### 5.2 Restoration is associated with larger subsequent excursions and less adverse excursion

The preregistered family contains 64 tests: two event families × two restoration definitions × four horizons × MFE/MAE, barrier resolution, and target-first conditional on resolution. Inference collapses events to one equal-weight within-date Spearman association, then bootstraps/sign-flips the daily correlations. Benjamini–Hochberg correction is applied across all 64 tests. Thus the effective independent clusters are at most 31 UTC dates, not 1,111 independent trades.

**15 of 64 tests pass BH q < 0.05.** The surviving pattern is concentrated in excursion size/adverse excursion and whether either barrier is reached:

- For high-rejection shorts, directional same-price restoration correlates with 120m MFE (rho +0.125, 95% CI +0.047 to +0.204, q=.038) and 180m MFE (+0.130, CI +0.052 to +0.212, q=.038). Its association with direction-adjusted MAE is negative at 120m (-0.139, CI -0.226 to -0.052, q=.038) and 180m (-0.123, CI -0.210 to -0.036, q=.049).
- For low-rejection longs, directional same-price restoration correlates with 60m MFE (+0.122, CI +0.041 to +0.203, q=.039) and 180m MFE (+0.134, CI +0.053 to +0.216, q=.038). Its association with MAE is negative at 30m (-0.140, q=.049), 60m (-0.151, q=.039), 120m (-0.150, q=.039) and 180m (-0.180, q=.035).
- Near-touch restoration also has selected positive MFE / negative MAE associations at longer horizons, but it is less consistent than same-price restoration.
- High-rejection short same-price restoration is associated with 30m barrier resolution (rho +0.143, CI +0.072 to +0.218, q=.035); the 120m resolution result is also significant, but uses only 12 dates and is less robust.

The signs suggest that stronger displayed-level recovery can accompany a more developed subsequent price path: more favourable excursion and less adverse excursion in the rejection direction. However, that alone does not show that the direction is more likely to win. A more active or volatile market can reach both target and stop barriers more readily.

### 5.3 It does not establish a better target-versus-stop choice

The 2R/2R midpoint first-passage outcomes show the following target-first shares across all events (neither is retained separately):

| Horizon | High-rejection short target-first | Stop-first | Neither | Low-rejection long target-first | Stop-first | Neither |
|---|---:|---:|---:|---:|---:|---:|
| 30m | 44.2% | 38.8% | 16.9% | 38.6% | 44.8% | 16.6% |
| 60m | 48.0% | 45.0% | 7.1% | 41.1% | 50.0% | 8.9% |
| 120m | 50.2% | 47.0% | 2.8% | 44.3% | 52.4% | 3.3% |
| 180m | 50.6% | 47.6% | 1.9% | 44.9% | 52.8% | 2.3% |

Crucially, **none of the restoration-feature tests for target-first conditional on a barrier being reached survives the 64-test BH correction**. The strongest supported interpretation is therefore a relationship with movement / barrier resolution, not a proven improvement in directional win probability. The table is also not an executable win rate.

## 6. What this says about other market participants

The data show that displayed liquidity at the same price often recovers after reductions, and that the recovery rate varies across events. The association with subsequent excursion suggests the book's ability to recover may be one footprint of a more active or resilient liquidity state.

But this feed cannot tell us whether the same trader replaced the quantity, whether a market maker replenished it, whether several participants contributed, or whether the observed recovery was simply a sequence of independent displayed orders. It cannot identify institutions, intentions, stop placement or deliberate price manipulation.

Do not describe a lower restoration rate as a confirmed market-maker withdrawal or a higher rate as confirmed institutional absorption.

## 7. Decision

**No entry filter, exit rule or strategy is promoted.** The 15 corrected associations are useful discovery evidence, but:
- This is an event-only analysis, not a matched-control comparison. The 97-pair pilot remains the separate matched-control evidence.
- The full-catalogue association does not establish that restoration improves target-first probability conditional on resolution.
- The outcomes are midpoint-only. No bid/ask fill, queue position, latency, partial-fill, market-impact, fee-tier or funding model is included.
- October is discovery data, not an independent holdout. November remains frozen for later validation.
- Same-price recovery is a displayed-book proxy, not proof of trade-triggered replenishment or participant identity.

## 8. Next experiment

The next useful step is not to tune a restoration threshold against these same October events. Instead:
1. Build an event-time matched-control sample across the full catalogue using pre-signal covariates, with strict non-overlap purging and adequate date support.
2. Test whether restoration adds information beyond pre-signal volatility, spread, depth, flow and event geometry; keep signal-bar and post-signal information out of matching.
3. If incremental information survives, run an executable bid/ask replay with depth sweeps, partial fills, conservative latency, actual fee-tier sensitivity, funding cashflows and dynamic structural invalidation / trailing exits.
4. Freeze the complete rule before using November as independent validation.

**Final classification: promising liquidity-state descriptor; not yet a directional trading edge.**


## 9. Independent rerun / reproducibility audit

The full-catalogue analysis was rerun after the initial report. Runs [50259479720](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50259479720) and [50262024115](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50262024115) both completed successfully. The latest run's artifact (17209804964) was downloaded and compared file-by-file with the initial successful analysis artifact (17208145622). All three CSVs are byte-identical:

- `full_rejection_event_features.csv`: SHA-256 `c300ad343fdb34d330e4dd99229503ec67ac8718d73cf5459421edebd5449f5d`.
- `full_rejection_event_outcomes.csv`: SHA-256 `f3dccf61b2ab7bc0cd9ffddddb5d66091be7c85c287e8e8b2bd5a8f151be44ed`.
- `full_rejection_restoration_associations.csv`: SHA-256 `c1f4f9ce30afa30b0e84452e1a090f154c46ab685fc5ac519b604a9cff0b8ba2`.

The rerun confirms the same 1,111-event feature table, 4,438 outcome rows, 64 association tests and 15 BH-significant associations. This is computational reproducibility on the same October inputs, not an independent sample or out-of-sample validation. No matched-control expansion or executable replay is represented by these reruns.
