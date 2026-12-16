# EXP-0041C pilot attempt 2 — execution failure / audit hold

- Workflow: [run 49912198273](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49912198273), run number 2, commit `4d8d2e1dca03fcb38c9620d32811620ab4c62db4`.
- Job `153828141523` is reported completed with conclusion `failure`. Python setup, dependency installation and `py_compile` completed successfully. The replay step is inconsistently still labelled `in_progress` by the jobs endpoint even though the run is completed/failed.
- The job log download endpoint returns a storage `BlobNotFound` response, and the run has no uploaded artifacts. Therefore the failing operation and exact exception cannot be established. Do not label this as a parser, HF download, memory, or runner failure without logs.
- No measurements were produced. This is an infrastructure/diagnostic failure, not a negative or positive market result. Do not repeat the same run unchanged.

## Static code audit before the next attempt

The current script has two correctness/performance issues that must be fixed before a rerun:

1. **Price precision:** book and trade prices are converted to binary `float` before forming the matching key. This can create false non-matches or accidental price equivalence. Preserve the original decimal price string from both CSV and L2 JSON and canonicalize with `Decimal`; use numeric conversion only for midpoint calculations. Confirm tick-size normalization from the instrument metadata before any tick rounding.
2. **Unnecessary full-month extraction:** the script extracts the entire October trade CSV before filtering one day in DuckDB. Stream the CSV member from the ZIP and write only rows for the requested UTC day, preserving the header and exact raw price text; then aggregate source-0 trades. This reduces disk I/O and removes a needless full-month intermediate file.

Additional audit requirements:
- Verify the L2 archive member schema and action semantics against actual records; snapshots reset the complete state and updates apply incrementally.
- Confirm exchange timestamp units and preserve event timestamps without float conversion.
- Report duplicate/out-of-order timestamps, snapshots, updates, missing book seconds and source-0 trade coverage.
- Keep exact-millisecond and same-second matches separate. Same-second matches are only temporal coincidence; neither match level proves a specific order execution.
- Reconcile matched quantity against both trade quantity and book reduction, and report residual reductions as ambiguous.
- Validate that the archive's native book quantity and trade size are comparable contract units before interpreting ratios.
- This remains a one-day measurement pilot, not a strategy test. No strategy or participant mechanism is promoted.

## Decision

**EXP-0041C remains uncompleted.** The first attempt also failed without an artifact; this second attempt likewise produced no artifact and has no retrievable logs. Fix the price-key precision and one-day trade extraction path, then run a small schema/record-count validation before the full-day replay. Do not scale to all October dates until the pilot passes.

## Corrective implementation committed

After this audit, the pilot script was updated in commits `30d306a94777978b32efe4e8e91e7b1ab2236e77` and `a77ccf0dd8d86876d57062779331ef9136859f1f`:
- Book price levels are now keyed by canonical Decimal strings rather than float keys.
- L2 JSON floating-point numbers are parsed as Decimal, preserving decimal price text through matching.
- The October ZIP CSV is streamed and only requested-day source-0 rows are written to the day-level intermediate file; the entire monthly CSV is no longer extracted to disk.
- Trade price is read as VARCHAR and canonicalized using Decimal.

This removes the two identified blockers in the implementation, but the corrected script has not yet produced a verified workflow result. The commit-triggered workflow run lookup returned no run at the time of this update. **Do not treat code changes as a successful pilot.** Before scaling, require a successful one-day run, inspect its artifact, and verify price-key joins and unit compatibility.
