# EXP-0045C — full rejection-catalogue L2 restoration extension

**Status:** frozen full-catalogue sample manifest validated; three extraction attempts [50236074608](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50236074608), [50236132537](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50236132537), and [50237414474](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50237414474) are in progress. The latest run's sample-preparation job passed and all three extraction shards are running; duplicate attempts may compete for compute until they finish. No full-catalogue L2 feature or outcome results yet. The overlap-aware analysis code passed compilation and all4 regression tests in run [50237365332](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50237365332).  
**Discovery:** October 2026 only.  
**Validation:** November remains frozen and unused.  
**Parent:** EXP-0043 rejection catalogue and EXP-0045C 97-pair restoration pilot.

## 1. Why extend

The 97-pair pilot found a side-specific same-price restoration footprint, strongest on bid-side support before high-rejection shorts. Its matched sample is small and its first-passage filter check was mixed. The next step is to calculate the same frozen feature definitions on the **entire EXP-0043 rejection catalogue**, rather than changing thresholds or looking for a better split on the 97 events.

## 2. Frozen population

Source: EXP-0043 opportunity-catalogue artifact from workflow 50090643372.
- 539 12-bar high-rejection shorts.
- 572 12-bar low-rejection longs.
- 1,111 total event samples across all 31 October dates.
- Event timestamps are at least 300 seconds apart, so the ±60s extraction windows do not overlap.
- Last selected event is October31 15:40 UTC, within the Q3 midpoint source coverage ending at 15:59:59 UTC.

The sample manifest is generated from the frozen EXP-0043 artifact by `scripts/build_exp0045c_rejection_samples.py`; no events or thresholds are retuned.

## 3. Extraction

Reconstruct the complete daily 5000-level L2 stream in exchange-event order and persist each event's ±60s window using the validated EXP-0045C extractor. Keep snapshot resets separate from live updates. Require 86,400 raw messages/day, 96 snapshots, 86,304 updates, zero out-of-order timestamps and zero invalid midpoint window messages. The three-shard workflow is `.github/workflows/exp0045c-full-rejection-window-extract.yml`.

## 4. Frozen feature definitions

Primary pre-signal window: 30 to 5 seconds before the signal close. Eligible depletion starts:
- live same-side price-level reduction;
- pre-reduction displayed quantity > 0;
- reduction price within 0–1bp of contemporaneous midpoint.

Follow the same sample/side/exact price level through the signal close for up to5s, including all later updates even if the level moves outside1bp. Collapse subsequent reductions into one depletion episode until restoration or 5s expiry.

- Same-price restoration: later-millisecond same-price quantity reaches pre-reduction quantity within1s/5s.
- Near-touch restoration: same condition, with the level still within1bp at the restoration update.
- Quantities remain native units.
- Primary directional sides: bid for high-rejection shorts; ask for low-rejection longs.
- Opposite side is a prespecified comparator.

This remains a displayed-book restoration proxy. No trade-triggered refill, cancellation, participant identity or market-maker intent is inferred.

## 5. Outcomes and inference

After extraction, join the features to the frozen EXP-0043 forward MFE/MAE columns and EXP-0044 first-passage rows for 2R/2R barriers at30m/60m/120m/180m. Test continuous directional restoration rates and prespecified horizons, not only median splits. Forward outcome windows overlap heavily even though event signal times are at least five minutes apart; therefore event rows within a UTC date must not be treated as independent. The analysis collapses each date to an equal-weight within-date Spearman association, then bootstraps and sign-flips the daily correlations. This treats all within-day serial dependence and overlapping forward paths as one date cluster. It also reports the number of eligible events and contributing dates per test. For first-passage barriers, test both (a) whether either barrier resolves before the horizon and (b) target-first conditional on resolution; report the neither share explicitly. Apply BH correction across the complete 64-test family (2 event families ×2 restoration definitions ×4 horizons ×[MFE, MAE, resolution, target-first conditional]). Report event counts, missing coverage, day effects, and sensitivity to same-price versus near-touch definition. This is conservative and leaves only 31 possible independent date clusters; it is not an independent holdout.

This is an **event-only extension**: it increases power but does not itself create a matched non-event control comparison. The 97-pair control sample remains the only matched-control evidence until a larger control pool is generated. October21–31 is not a pristine holdout because previous October research has already used those dates.

## 6. Decision gate

No strategy promotion from this extension alone. A candidate must show stable forward outcomes, then pass a separate executable replay with bid/ask, depth sweep, partial fills, latency, fee sensitivity, funding where relevant, and dynamic structural invalidation/target/trailing exits. November remains frozen for later independent validation.


## 7. Frozen analysis implementation

After all three L2 shards pass daily QA, run `scripts/analyze_exp0045c_full_rejection_restoration.py` against the full event manifest, three shard artifacts, the frozen EXP-0043 opportunity catalogue and EXP-0044 first-passage artifact. It emits one feature row per frozen event, the 1s/5s same-price and near-touch restoration rates on the directional side, and association tests against direction-adjusted MFE/MAE at30m/60m/120m/180m plus 2R/2R target-first outcomes. The association family is64 tests (2 event families ×2 restoration definitions ×4 MFE/MAE horizons ×2 outcomes plus2×2×4 barrier horizons), with date-cluster bootstrap intervals, within-date feature permutation p-values and BH correction. Missing event feature coverage is retained as missing, not filled with zero. This is event-only and does not replace matched-control or executable evidence.


Code validation: workflow [50236921662](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50236921662) passed Python compilation and all four regression tests across the restoration and full-catalogue association helpers.


The automated downstream analysis workflow is `.github/workflows/exp0045c-full-restoration-analysis.yml`; it runs only after a successful full-catalogue extraction and publishes the 1,111-event feature and outcome tables. The analysis uses equal-weight daily rank associations and separates barrier resolution from target-first conditional on resolution.


## 8. Analysis-window audit correction (18 Dec 2026)

A code audit found the first full-catalogue analysis implementation truncated each event's L2 update stream at the signal close. This would have excluded the prespecified post-close five-second observation period needed to identify restoration after a pre-signal depletion. The analysis now retains updates from 30 seconds before through 5 seconds after signal close; depletion starts remain restricted to the frozen pre-signal 30-to-5-second window. A regression test explicitly checks inclusion through +5,000ms and exclusion after it. The sample-manifest diagnostic now computes its reported minimum event spacing from sorted timestamps. Commits: analysis-window fix `085734a5c9f30b0a53c3c3721738dca91ca08a6b`, explicit helper/test `8ee98e9600d564baabacaa6de1a9f4e57512e254` / `37e8fce7a723f46aca1586aa85a5e8314edb7c27`, sorted-spacing fix `85701ff3b0671a51e32af359ccb54b932b01da89`. Validation run `50238096904` was queued at last check. No full-catalogue feature or outcome result is accepted until this corrected code passes and the extraction shards pass QA.
