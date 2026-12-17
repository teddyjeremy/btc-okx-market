# EXP-0041C pilot attempt 5 — runner shutdown during replay

- Workflow: [run 50018577541](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50018577541), run number 5; job `154185882645`.
- Dependency installation and Python syntax validation succeeded. The replay step was marked `cancelled`; the artifact upload step was skipped. No artifact exists.
- The job log endpoint returned a missing log blob, so the exact last executed statement and shutdown initiator cannot be established from available evidence.
- The previous attempt 4 log established that trade extraction and the full book replay completed before cancellation in the post-replay matching stage. Attempt 5 has no accessible logs to confirm that it reached the same point. Do not assume it did.
- A code review found a major avoidable CPU cost in the book replay: the script recalculated the best ask and best bid by scanning every displayed price level after every record (up to roughly 5,000 levels per side). The replay has 86,400 records; this needlessly repeated full-book scans.
- Corrective optimization commit `6c9ef626a60c77f02aadcf34c5f53bc129e9ed71` caches best bid/ask, updates them incrementally when a better level appears, and rescans a side only when its current best level is removed. Full scans are still required at each snapshot. The change preserves the intended midpoint definition but has not yet been validated by a completed artifact.
- The prior attempt 4's parser progress counts (72,065,031 monthly rows scanned, 2,633,238 October 7 source-0 rows retained, 1,179,966 trade groups and 86,400 book records) are not attempt 5 results.
- **Decision: attempt 5 incomplete; no matching, cancellation, replenishment or strategy result.** Keep the one-day October pilot only. Validate cached top-of-book logic and timestamp ordering before interpreting the next completed run.
