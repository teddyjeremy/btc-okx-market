# EXP-0041C pilot attempt 5 — runner shutdown during price-level matching

- Workflow: [run 50018577541](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50018577541), run number 5; job `154185882645`; checked-out commit `92e3ffb573f04b15ad9c7ffd85a1f3405063b375`.
- Dependency installation and `py_compile` succeeded. The job log is now available and identifies the last completed stages; the earlier note that logs were unavailable was incorrect and is superseded by this audit.
- Verified progress:
  - Downloaded the October 7 5000-level book archive (148,497,291 bytes) and October monthly trade archive (421,898,309 bytes).
  - Scanned 72,065,031 monthly trade rows and retained 2,633,238 October 7 BTC-USDT-SWAP source-0 rows.
  - Aggregated those trades into 1,179,966 timestamp/price/side rows.
  - Replayed all 86,400 book records: 96 snapshots and 86,304 incremental updates.
- The last successful log message was: “Book replay complete … Matching price levels.” About 44 seconds later, the runner logged that it had received a shutdown signal and the operation was cancelled. The replay step concluded `cancelled`; artifact upload was skipped. No artifact exists.
- The log does not identify who or what initiated the shutdown. Do not attribute it to memory, CPU, timeout, or user action without evidence. The workflow timeout is 180 minutes; this run lasted about 8 minutes, so the configured job timeout was not reached.
- The script had already been optimized to cache best bid/ask rather than rescanning the full book on every record. Therefore the prior hypothesis about repeated full-book scans is not a sufficient explanation for this attempt.
- The matching implementation still has a large in-memory aggregation phase: it materializes timestamp/side/price changes, then builds second/side/price aggregates and later grouped event summaries. The cancellation point is consistent with the process entering this phase, but the log does not prove a specific memory or CPU bottleneck.
- **Decision: attempt 5 is incomplete.** No exact-ms or same-second match ratio, unmatched-reduction ratio, same-price replenishment statistic, event outcome or market finding was produced. Unmatched reductions remain ambiguous, not cancellations; later same-price additions remain replenishment-consistent only.
- **Next engineering step:** split the pilot into durable stages. First persist the validated day-level trade aggregates and replayed book-change records to an intermediate artifact, then run price-level matching and event summarisation in a separate job. Add row-count, timestamp-range, out-of-order, unit and quantity reconciliation checks at the stage boundary. Do not repeatedly rerun the same monolithic process or scale beyond October 7 until the staged pilot completes and its artifact is audited.
- October 2026 remains the discovery dataset; November remains reserved for frozen-rule validation.
