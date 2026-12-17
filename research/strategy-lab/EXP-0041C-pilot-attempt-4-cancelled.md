# EXP-0041C pilot attempt 4 — runner shutdown during matching

- Workflow: [run 49922428824](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49922428824), run number 4; checked-out commit `a77ccf0dd8d86876d57062779331ef9136859f1f`.
- Job `153897322042` completed with conclusion `failure`; its replay step was explicitly marked `cancelled`. The runner log records a shutdown signal and operation cancellation after book replay. It does not identify who or what initiated the shutdown, so the cause is unknown. No artifact was uploaded.
- Successful work before cancellation:
  - Downloaded October 7 5000-level book archive (148,497,291 bytes) and October trades archive (421,898,309 bytes).
  - Scanned all 72,065,031 monthly trade rows; retained 2,633,238 October 7 BTC-USDT-SWAP source-0 rows.
  - Aggregated retained trades into 1,179,966 timestamp/price/side groups.
  - Replayed 86,400 book records: 96 snapshots and 86,304 updates.
- Cancellation occurred after the log line confirming book replay completion and while the script was performing the price-level matching/summary stage. No price-level match ratios, event summaries, or market conclusions were produced.
- Corrective implementation commit `92e3ffb573f04b15ad9c7ffd85a1f3405063b375` adds progress checkpoints after trade extraction, trade aggregation, book replay, price-level table creation and event-table creation; it also simplifies the DuckDB size filter. The checkpoint changes are intended to make the last completed stage visible in runner logs and in any surviving output directory. They do not change the matching definitions.
- The current workflow has no separate artifact-persistence job; a hard runner shutdown can prevent the `if: always()` upload step from running, as happened here. A future run must be audited from its job log and artifact list; absence of an artifact is not a zero-result finding.
- Matching definitions remain: source-0 buy trades are compared to ask reductions and source-0 sell trades to bid reductions; exact-millisecond and same-second same-price matches are reported separately. A match is execution-associated evidence, not proof of causality. Residual unmatched reduction remains ambiguous; later same-price additions are replenishment-consistent only.
- **Decision: incomplete implementation run; no edge, cancellation rate, replenishment rate, or participant behaviour finding is promoted.** Do not scale beyond the one-day October 7 pilot until this run completes and native quantity-unit compatibility and archive schema are audited. October remains the discovery dataset; November is reserved.
