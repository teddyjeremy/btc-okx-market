# EXP-0045C targeted event-window L2 extraction — engineering note

**Status:** implementation validated; first Oct7 pilot invalidated due incorrect event fixture; corrected fixture rerun in progress.

## Why this stage exists

The EXP-0041C daily pilot is a source-ledger QA pipeline, not an efficient month-wide strategy-research pipeline. It writes every live price-level delta for a day and its matching stage scans the full monthly trade ZIP again for each selected day. Repeating that design across 31 dates would multiply trade-archive I/O and create large intermediate artifacts unrelated to the event windows.

EXP-0045C instead needs exchange-event-time book state around the frozen EXP-0043 event catalogue and pre-signal-matched control timestamps. The full L2 state must still be replayed in order so that the book is correct at each window boundary, but only rows inside selected windows should be persisted.

## Added implementation

- `scripts/prepare_exp0045c_event_windows.py`
- `scripts/test_exp0045c_event_windows.py`
- `research/strategy-lab/fixtures/EXP-0045C-OCT07-REJECTION-EVENTS.csv` — frozen 42-event October 7 sample (18 high-rejection shorts, 24 low-rejection longs), generated from the EXP-0043 opportunity catalogue.
- Existing `.github/workflows/exp0041c-staged-pilot.yml` validation job now compiles and runs the new script tests on relevant pushes.

Validation: GitHub Actions run 50111137188 completed successfully. Compilation, the existing trade-matching grain regression, and the new targeted-window input-guard tests all passed. The replay and matching jobs were intentionally skipped because this was a push-triggered validation run, not a data replay.

The extractor accepts a CSV with a unique `sample_id` (or `event_id`), a timestamp column (`timestamp_sec`, `entry_sec`, `signal_close_sec`, or `sec`), and optional `role`, `family`, and `direction`. It filters to the requested October UTC day, defaults to 60 seconds before and after each timestamp, downloads that day's 5000-level OKX archive, and replays the complete book in raw exchange-event order.

It emits:
1. `window_updates.csv.gz`: live update price-level changes only, repeated per sample where windows overlap; includes old/new/add/reduce quantity and midpoint before/after.
2. `window_states.csv.gz`: raw book message states during each selected window, including snapshots and updates.
3. `window_start_depth.csv`: reconstructed displayed depth in 0–1, 1–2, 2–5 and 5–10 bps bands at the first message at/after each window start, with the actual prior-state timestamp and age.
4. `window_start_levels.csv.gz`: individual price-level quantities within 10 bps at each window start. This is required to replay depth changes from the baseline; the band totals alone would not be sufficient.
5. `metadata.json`: raw archive QA counts, output counts, window definitions and limitations.

Snapshot messages reset the in-memory book but are not emitted as live add/reduce events. Decimal quantities are retained. Out-of-order timestamps cause the output to be rejected. A missing/invalid midpoint is retained as missing rather than forward-filled.

## Important interpretation safeguards

- Book reductions are displayed-depth changes, not automatically cancellations.
- Same-millisecond trade/book overlap remains ambiguous.
- Re-additions at the same price are only candidate replenishment footprints, not proof of iceberg orders or a single participant.
- Native quantities remain native; no BTC conversion is assumed.
- The window-start depth timestamp is the last raw book message before the first message at/after the requested start; its age is recorded.
- Overlapping windows intentionally duplicate rows by sample ID. Any later inference must deduplicate the underlying event/control timestamp appropriately and purge overlapping outcome windows.
- This extractor does not yet join trades, compute matched-control features, or replay executable fills.

## October 7 pilot dispatch

The first pilot (workflow **50113164868**, artifact **17147180049**) completed technically but is **invalid for event analysis**: only 23/42 rows matched the EXP-0043 catalogue on timestamp, family and direction; 18 submitted timestamps were not catalogue events, 18 true events were omitted, and one overlapping timestamp had the wrong label. The correct cohort is 18 high-rejection shorts and 24 low-rejection longs. The fixture has been regenerated directly from EXP-0043 and an exact timestamp/family/direction regression test added. Corrected fixture commit 1d014eed91fb5e394af1feaac3b867ec004afc21; manifest test commit 06cc5ca394d186cb13765c0a359495e82d0dabbe. Corrected run **50119201960** passed validation and its extraction is in progress. Do not use the first artifact's event-window outputs. See `EXP-0045C-OCT07-TARGETED-WINDOW-EXTRACTION-QA.md`.

## Run contract and next gates

1. Supply the frozen event timestamps and separately generated, pre-signal-matched controls as a single CSV with unique sample IDs. Matching covariates must end before the signal bar begins; never match on signal-bar flow, close location or rejection geometry.
2. Run October 7 first and compare the reconstructed states/spreads to the validated EXP-0041C October 7 fixture and EXP-0045A/B diagnostics.
3. Only after that regression passes, run the remaining October dates.
4. Scan the monthly source-0 trade archive once for all selected dates/windows, rather than once per day. Preserve source 1/RPI separately.
5. Compute depth-normalised changes, churn, quote retreat, trade/book timing, candidate replenishment and price-progress-per-unit-flow; use matched controls, overlap purging, date-cluster bootstrap and BH-FDR.
6. Only then perform executable bid/ask/depth-aware dynamic-stop and dynamic-target replay. November remains untouched.

**Current decision:** the first Oct7 extraction is invalid due fixture mismatch. The earlier EXP-0045B figures are not contradicted by that invalid artifact; they remain exploratory pending a valid rerun. No matched-control result or strategy edge is claimed.
