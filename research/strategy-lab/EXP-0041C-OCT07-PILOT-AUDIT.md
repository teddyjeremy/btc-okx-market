# EXP-0041C — October 7 source-data pilot audit

**Run:** [GitHub Actions 50055809228](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50055809228)  
**Date:** 2026-10-07 UTC  
**Status:** Stage 1 replay and Stage 2 matching completed; interpretation remains provisional.  
**Artifacts:** [Matching results, artifact 17119885864](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50055809228/artifacts/17119885864) · [Book-stage artifact, 17116834334](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50055809228/artifacts/17116834334)

## 1. Execution and coverage audit

All three jobs passed: synthetic validation, book replay and trade matching. Stage 1 replayed 86,400 one-second book records: 96 snapshots and 86,304 updates, with zero out-of-order timestamps. It produced 86,400 valid midpoint seconds from 00:00:00 through 23:59:59 UTC.

The replay persisted 47,807 snapshot-reset delta rows and 30,035,438 live-update delta rows. Snapshot-reset rows were excluded from execution matching.

Stage 2 scanned the monthly trade archive's 72,065,031 rows and retained 2,633,238 October 7 BTC-USDT-SWAP source-0 trade rows. No invalid/non-millisecond timestamps were counted. All 24 UTC-hour partitions completed. The hourly book-update and matched-output row counts reconcile exactly (30,035,438 each).

## 2. Initial aggregate matching output

All quantities below are the source-native values emitted by the pipeline. They are **not yet certified as directly comparable units** pending a contract/specification audit.

| Measure | Result |
|---|---:|
| Gross displayed book additions | 1,372,223,533.63 |
| Gross displayed book reductions | 1,372,175,396.45134 |
| Same-second, same-side, same-price overlap capped at gross reduction | 876,236.3100009758 |
| Residual not overlapped by source-0 same-second trade volume | 1,371,299,160.141722 |
| Exact-millisecond overlap | 1,288.0499999999993 |
| Same-second overlap / gross reductions | 0.063857% |
| Exact-ms overlap / gross reductions | 0.000093869% |
| Side-second rows with any same-second overlap | 59,742 / 172,608 (34.6114%) |
| Side-second rows with any exact-ms overlap | 218 / 172,608 (0.1263%) |

The gross-addition total from the exported side/second CSV is 1,372,223,533.63 native units. The CSV is emitted as decimal text and read here through floating-point parsing for diagnostics; preserve the original CSV strings/metadata precision for any downstream calculation.

By side:
- Ask reductions: 690,160,778.75; same-second overlap 454,870.50; exact-ms overlap 742.75.
- Bid reductions: 682,014,617.73; same-second overlap 421,365.81; exact-ms overlap 545.30.

For rows with a positive reduction, the median row-level same-second match ratio is zero; the 99th percentile is approximately 1.9588%, and the maximum is approximately 66.0457%. This illustrates a highly sparse/uneven overlap distribution rather than a broad matching of reductions to aggressive trades.

## 3. Hourly same-second overlap diagnostic

| UTC hour | Gross reductions (native) | Same-second overlap (native) | Overlap / reductions | Side-second rows with overlap |
|---:|---:|---:|---:|---:|
| 00 | 40,910,599.51 | 12,088.54 | 0.0295% | 27.0% |
| 01 | 54,867,770.86 | 49,222.15 | 0.0897% | 36.8% |
| 02 | 91,951,772.41 | 93,951.54 | 0.1022% | 45.6% |
| 03 | 53,067,962.65 | 45,373.79 | 0.0855% | 41.5% |
| 04 | 46,304,909.69 | 23,896.99 | 0.0516% | 35.0% |
| 05 | 43,440,861.45 | 18,873.61 | 0.0434% | 36.1% |
| 06 | 44,588,283.06 | 21,277.32 | 0.0477% | 33.2% |
| 07 | 44,810,917.90 | 22,762.29 | 0.0508% | 31.1% |
| 08 | 50,442,980.98 | 32,858.64 | 0.0651% | 34.4% |
| 09 | 57,987,116.56 | 47,474.70 | 0.0819% | 39.2% |
| 10 | 68,265,429.99 | 53,095.98 | 0.0778% | 38.8% |
| 11 | 60,948,194.17 | 33,858.27 | 0.0556% | 36.1% |
| 12 | 65,401,581.85 | 53,580.25 | 0.0819% | 38.2% |
| 13 | 98,803,431.83 | 93,453.49 | 0.0946% | 43.1% |
| 14 | 81,890,703.80 | 50,531.47 | 0.0617% | 40.8% |
| 15 | 71,938,039.95 | 54,986.76 | 0.0764% | 40.9% |
| 16 | 63,893,957.66 | 48,789.10 | 0.0764% | 37.4% |
| 17 | 64,948,558.30 | 31,174.06 | 0.0480% | 32.3% |
| 18 | 54,479,754.88 | 19,478.35 | 0.0358% | 27.8% |
| 19 | 52,058,790.32 | 11,933.74 | 0.0229% | 24.9% |
| 20 | 46,388,572.26 | 15,857.15 | 0.0342% | 28.2% |
| 21 | 35,924,239.93 | 17,144.78 | 0.0477% | 29.3% |
| 22 | 39,719,456.06 | 12,316.62 | 0.0310% | 25.1% |
| 23 | 39,141,510.41 | 12,256.72 | 0.0313% | 27.8% |

The hourly variation is descriptive only. It is not evidence of a time-of-day trading edge.

## 4. What this does and does not establish

**Established by this pilot**
- The staged replay and memory-bounded hourly matching pipeline completed for October 7.
- Snapshot resets were kept out of the live-update matching input.
- Source-0 trades were grouped by UTC hour and matched by side and exact decimal price.
- Trade volume is not reused across multiple book reductions within a second/side/price group.
- Same-second and exact-millisecond overlaps are now measurable and auditable.

**Not established**
- Same-second overlap is not causal proof: the code does not establish whether the trade preceded or followed the book update within that second.
- Exact-ms equality is a timestamp coincidence, not proof of execution causality or a common event sequence.
- The unmatched residual is not a cancellation estimate. It may include cancellations, amendments, repricing, non-trade reductions, unit mismatch, source omissions or timing differences.
- Same-price additions after reductions have not yet been linked into replenishment episodes.
- No forward-price outcome or strategy test has been run from this pilot.
- No market maker, institution, retail trader or individual participant has been identified.

**Critical unit/provenance warning:** The displayed-book reduction aggregate is extremely large relative to the same-second source-0 overlap. Before interpreting any ratio as an economic fraction, independently verify OKX's size units and scaling for both the 5000-level order-book archive and the public trades archive, including instrument contract multiplier/face value and whether the depth size is expressed in contracts or another native unit. Do not normalize by an assumed multiplier.

## 5. Research decision

This is an engineering milestone and an initial matching diagnostic, **not an exploitable edge**. Do not promote the 0.0639% same-second overlap as a cancellation rate or infer that 99.9361% of displayed reductions were cancellations.

Keep October 7 as a completed pilot, not as a representative October-wide estimate. October 21–31 and all other dates must be treated as discovery data, not independent holdouts.

## 6. Next tasks, in order

### Batch 1A — Validate source units and matching semantics
1. Verify the official OKX historical L2 and public-trade size semantics for BTC-USDT-SWAP.
2. Compare native trade-size distributions and book-level quantity distributions; document any conversion only when supported by source specification.
3. Add causal ordering buckets: book reduction before trade, same millisecond (ambiguous ordering), and reduction after trade. Do not label same-second overlap as execution matching without ordering.
4. Audit whether a book update's size is a new absolute level state and confirm the replay's old-to-new delta calculation against sampled raw update sequences.
5. Check source-0 vs source-1/RPI coverage and preserve separate analysis.

### Batch 1B — Passive liquidity transitions
6. Build price-level episodes: add, reduce, persist, replenish, migrate and disappear, with explicit elapsed-time windows.
7. Link reductions to aggressive prints only under a clearly stated time/price/side rule; retain unmatched as ambiguous.
8. Separate near-touch liquidity from deeper book levels; test depth bands by distance from contemporaneous midpoint.
9. Measure replenishment after aggressive executions and whether it slows, absorbs or fails to stop price movement.
10. Compare each event family with matched non-event controls and use non-overlapping event windows / date-clustered uncertainty.

### Batch 1C — Expand only after pilot QA
11. Run the corrected pipeline on a small, deliberately varied set of October dates (quiet, high-volume, trending and ranging days), then audit each date.
12. Expand to the full October month only after units, ordering and reconciliation are accepted.
13. Add the resulting evidence to player-behaviour research: passive-liquidity providers, aggressive takers, possible liquidity withdrawal and absorption footprints. Keep participant identity claims explicitly probabilistic.

**Promotion rule:** no behavioural edge is promoted until it is replicated across separate October dates, survives matched controls and realistic costs, and is then frozen for independent November validation.


## 7. Official OKX quantity-unit check

The current OKX API guide specifies that order-book level quantity is a **number of contracts for derivatives** and that public trade `sz` is also a **number of contracts for FUTURES/SWAP/OPTION**. It separately defines `ctVal` as the face value of one contract; for linear BTC-USDT-SWAP the documentation gives 0.01 BTC as an example, while the actual instrument metadata is authoritative. See [OKX API guide — order book and public trades](https://www.okx.com/docs-v5/en/).

This resolves the generic unit question at the API-schema level: if the archived 5000-level book and trade files preserve these native OKX fields for the same BTC-USDT-SWAP instrument, their raw quantities are both contract counts and can be compared without converting one side to BTC first. However:
- This does **not** explain the very large gross book-reduction total; it may reflect cumulative full-depth liquidity churn and non-execution state changes.
- It does not turn the 99.936% unmatched residual into cancellations.
- To express quantities in BTC or USDT notional, retrieve and record the instrument's historical `ctVal`, `ctMult`, `ctValCcy` and contract type for the relevant date. Do not blindly apply the documentation's illustrative 0.01 BTC example as a historical constant.
- Confirm the archived schema is the same API field semantics by checking raw sample records and dataset collection code before treating this as fully closed.

The unit audit is therefore **API-definition checked; historical contract-value conversion still pending**.


## 8. Exploratory depth-distance diagnostic (second-level midpoint proxy)

The 24 per-price-level output partitions were joined to the one-second midpoint table. For each row, distance was calculated as ask price minus midpoint or midpoint minus bid price, in basis points. This is only an exploratory proxy: the midpoint is the final valid midpoint recorded for that second, not the midpoint at the individual book-update timestamp.

| Distance from second midpoint | Rows | Gross reductions (native) | Same-second overlap (native) | Same-second overlap / reductions | Share of all same-second overlap |
|---|---:|---:|---:|---:|---:|
| 0–1 bps | 3,813,647 | 71,425,170 | 767,316.84 | 1.0743% | 90.5245% |
| 1–2 bps | 3,661,201 | 69,576,460 | 48,225.64 | 0.0693% | 5.6894% |
| 2–5 bps | 7,054,592 | 101,952,300 | 22,188.66 | 0.0218% | 2.6177% |
| 5–10 bps | 5,514,865 | 344,914,100 | 7,441.44 | 0.0022% | 0.8779% |
| 10–25 bps | 5,129,029 | 513,465,400 | 2,461.43 | 0.0005% | 0.2904% |
| 25–50 bps | 1,813,699 | 196,848,900 | 0.00 | 0.0000% | 0.0000% |
| 50–100 bps | 2,342,378 | 51,802,320 | 0.00 | 0.0000% | 0.0000% |
| >100 bps | 4,646 | 28,033.50 | 0.00 | 0.0000% | 0.0000% |

A further 701,381 rows (2.335% of all output rows) had a negative signed distance relative to the second's final midpoint. These rows carried 22,162,773.90 gross reductions, 28,602.30 same-second overlap and zero gross additions. This is consistent with within-second price/midpoint movement making a level that was on one side earlier appear across the final midpoint; it demonstrates why final-second midpoint is not a valid event-time depth classifier. Those rows are excluded from the non-negative distance bins above.

**Exploratory observation:** 90.5% of same-second overlap volume lies within 1 bp of the final second midpoint, and the same-second overlap / gross reduction ratio is much higher in that band than deeper bands. This is a useful near-touch hypothesis for follow-up, not proof of executions, cancellations, market-maker activity or a trading edge. It may partly reflect the expected fact that aggressive trades execute at or near the touch.

**Required next correction:** replay or retain best bid/ask/midpoint at each individual update timestamp and calculate event-time distance. Then repeat the distance analysis with causal event ordering and matched controls. Keep negative-distance events as their own category until their event-time location is resolved.


## 9. Event-time midpoint instrumentation added (2026-12-17)

The Stage 1 replay now writes an additional compressed artifact, `book_event_states.csv.gz`, with one row for every raw L2 message: exchange timestamp in milliseconds, UTC second, message action, best bid, best ask and midpoint after applying that message. Snapshot rows are retained in this state ledger because they establish/re-establish the book; the existing `book_deltas.csv.gz` continues to mark snapshot-reset deltas separately so they remain excluded from trade matching. The original one-second midpoint file remains for compatibility.

Code commit: [0662920](https://github.com/teddyjeremy/btc-okx-market/commit/0662920403d236bca139f230cad376b14932e87b).

**Status: instrumentation committed, not yet source-run validated.** The October 7 artifacts previously analysed do not contain this new per-message state file. Do not reuse the old final-second midpoint bins as event-time results. The next manual dispatch must confirm 86,400 event-state rows, valid/crossed/missing midpoint counts, timestamp monotonicity, and consistency of the last valid event midpoint per second with the legacy midpoint output. Only then should per-price-level rows be reclassified by event-time distance and temporal order.

No market conclusion changes: same-second overlap remains descriptive, unmatched reductions remain ambiguous, and no participant or strategy edge is promoted.


## 10. Event-sequence join and contemporaneous distance pipeline (2026-12-17)

Stage 1 now assigns a monotonically increasing `event_seq` to every raw L2 message and writes it to both the delta ledger and the event-state ledger. This is required because exchange timestamps can be shared by multiple book messages; joining on milliseconds alone could attach the wrong post-message midpoint. Stage 2 loads the event-state midpoint keyed by `event_seq` and attaches it to each live update before aggregation. Its price-level output now includes gross reductions partitioned by absolute distance from the event-time midpoint: 0–1, 1–2, 2–5 and >=5 bps, plus reductions with a valid midpoint.

Commits: Stage 1 sequence key [88c5d42](https://github.com/teddyjeremy/btc-okx-market/commit/88c5d42a7f6aab0f043aa4e2b98fddaa95378b3e); Stage 2 join/buckets [ea4af81](https://github.com/teddyjeremy/btc-okx-market/commit/ea4af81f04ef5f4baa3fd8b94f394a4e76d294b0); regression test [54cbba3](https://github.com/teddyjeremy/btc-okx-market/commit/54cbba353469c6f6a1816fb577a9720f7a46e0e4).

Validation history: run [50070120898](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50070120898) failed because the new regression test appended after `con.close()`; the production scripts compiled successfully and the existing matching/precision/boundary tests passed. The test was corrected to close the connection only after the event-time join test. Validation run [50070224639](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50070224639) is queued at the time of this update. No source-data run has yet tested the new output. No event-time distance or cancellation findings are claimed until that validation and the October 7 source replay succeed.


### Validation follow-up (run 37)

Run [50070224639](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50070224639) compiled all three scripts but failed the new synthetic event-time distance assertion. The SQL result was correct: for price 100.01, midpoint 100.00, distance was approximately 1 bp; for the same price against midpoint 101.00, distance was approximately 98.0198 bps. The test had an incorrect expected value (~0.99 bps), not a production-code failure. Corrected expected value committed as [4d15c69](https://github.com/teddyjeremy/btc-okx-market/commit/4d15c6979f1da9d9c1a92a5820dcc4cdd9b75a42). Validation run [50070369455](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50070369455) is queued. No source replay has been run with this new pipeline.


**Validation passed:** [run 50070369455](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50070369455), validation job completed successfully, including Python compilation and all synthetic regressions (same-second no-reuse, Decimal precision, timestamp/hour boundaries, same-millisecond distinct event-state join and event-time distance). Replay/matching were skipped because this was a push-triggered validation. The new event-time pipeline is therefore synthetically validated, not yet source-data validated.


## 17. EXP-0041C code audit — missing event_seq assignment found and fixed (2026-12-17)

A source review after synthetic validation found a production defect the previous tests had not exercised: Stage 1 wrote `event_seq` into both ledgers but never assigned it inside the raw-message loop. The first source-data replay after the event-sequence change would therefore have failed with an undefined variable on the first snapshot/update message. This was not a market-data finding; it invalidates any claim that the event-sequence implementation was ready for source replay.

- Fixed Stage 1 by assigning `event_seq=records` immediately after incrementing the raw-message counter. Since `records` increments once for every non-empty raw L2 message, this produces a unique, increasing sequence across snapshots and updates.
- Added a regression guard to the existing validation script that checks Stage 1 contains the per-message sequence assignment.
- Fix commit: [bfebbe7](https://github.com/teddyjeremy/btc-okx-market/commit/bfebbe7954a8ce84e12b6203de3019630191ff31).
- Regression commit: [c555536](https://github.com/teddyjeremy/btc-okx-market/commit/c555536c07eaf09f1a5495384fa5bc0ceb3b90e5).
- Validation status: **passed** on the corrected code. Push runs [50072589038](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50072589038) and [50072596267](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50072596267) both completed successfully; the latter includes the new event-sequence regression. As expected for push events, replay and matching were skipped. This validates the code path synthetically, not the October source artifact.
- Source replay status: not run. The October 7 replay remains blocked until the new validation passes and the user manually dispatches `.github/workflows/exp0041c-staged-pilot.yml` with date `2026-10-07`.

Do not interpret old second-midpoint distance bins as event-time results. After the corrected source run, first verify 86,400 raw event-state rows, unique contiguous event_seq, monotonic exchange timestamps (allowing equal timestamps), valid/crossed/missing midpoint counts, and last-valid-event-midpoint agreement with the legacy per-second midpoint file. Then calculate causal trade-order buckets; same-millisecond events remain ambiguous unless an authoritative sequence ordering exists. No cancellation, player identity, replenishment, or trading edge is promoted.


## 18. EXP-0041C October 7 source-data pilot completed (2026-12-17)

Workflow [50072861651](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50072861651) completed successfully across validate, replay, and matching jobs. The manual dispatch input was `2026-10-07`. Artifacts: book stage [17127387498](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50072861651/artifacts/17127387498), matching results [17128192877](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50072861651/artifacts/17128192877).

### Stage 1 source replay
- 86,400 raw L2 messages: 96 snapshots + 86,304 updates; zero out-of-order timestamps.
- 86,400 valid per-second midpoint rows, covering 2026-10-07 00:00:00 through 23:59:59 UTC.
- 47,807 snapshot-reset delta rows kept separately; 30,035,438 live-update price-level rows.
- Event-state ledger 787,880 bytes; delta ledger 163,911,136 bytes.

### Stage 2 trade matching
- Scanned all 72,065,031 rows in the October monthly trade archive; retained 2,633,238 October 7 BTC-USDT-SWAP source-0 trades. Invalid/non-millisecond timestamps: 0. All 24 UTC-hour partitions completed.
- Gross displayed reductions: 1,372,175,396.4513295 native units.
- Same-second, same-side, same-price aggregate trade overlap capped against reductions: 876,236.3100009932 units (0.0638574567% of gross reductions).
- Exact-millisecond, same-side, same-price overlap: 1,288.0499999999993 units (0.0000938692% of gross reductions).
- Unmatched same-second residual: 1,371,299,160.1417348 units. This is **not** a cancellation quantity or cancellation rate.

### Interpretation and limitations
The tiny same-second/exact-ms overlap shows that this simple public source-0 same-price matching rule explains very little of the gross reduction quantity in this one-day pilot. It does not establish that the rest was cancelled: reductions can reflect executions not represented in the joined source subset, queue/aggregation and message timing effects, price-level changes, snapshot/reconstruction issues, or other unclassified mechanisms. Same-second overlap is not causal proof; exact-ms overlap is still ambiguous without a trusted cross-feed event sequence. Source-1 RPI prints are excluded. Native quantities are not yet converted to BTC/notional using a verified historical contract specification. No participant identity or intent is observable.

### Next required work before any behavioural conclusion
1. Independently QA event-state sequence continuity, monotonic/equal timestamp handling, valid/crossed/missing midpoints, and per-second legacy midpoint agreement.
2. Rebuild trade/book temporal ordering into strictly earlier, same-millisecond ambiguous, and strictly later buckets, while preventing trade-volume reuse and retaining side/price matching grain.
3. Measure price-level replenishment after reductions, distinguishing new additions from snapshot resets and avoiding treating repeated updates as independent episodes.
4. Add near-touch versus depth bands, event-time midpoint/quote response, and forward midpoint outcomes with matched controls and dependence-aware inference.
5. Repeat selected diagnostics on additional October dates before considering any strategy rule. October 7 is a pilot day, not independent validation; November remains reserved for frozen-rule validation.

No cancellation mechanism, market-maker behaviour, institution identity, or trading edge is promoted by this pilot.


## 19. Event-state QA hardening added after first source pilot (2026-12-17)

After reviewing the successful October 7 artifact logs, Stage 2 was extended to audit the event-state ledger before matching trades:
- event-state row count and expected sequential event_seq values (gap/duplicate counter);
- non-decreasing exchange timestamps (equal timestamps are allowed);
- valid versus missing/invalid midpoint event counts;
- last event midpoint per second compared with the legacy one-second midpoint file, with exact Decimal comparison;
- fail-fast if sequence, timestamp ordering, or midpoint consistency checks fail.

Code commit: [ccec1a8](https://github.com/teddyjeremy/btc-okx-market/commit/ccec1a834939bbb4929bbb0a02dc21f6351feb32). Push validation [50082598505](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50082598505) subsequently completed successfully (compile and synthetic regressions passed; replay/matching skipped as expected for a push event). Even if the lightweight validation succeeds, the new source-ledger QA only runs during a workflow_dispatch replay/matching run; the already completed October 7 artifact predates this added QA and must not be described as having passed it. Re-run October 7 after the push validation passes to obtain those actual QA counts.



## Current follow-up status (2026-12-19)

The October 7 pilot remains complete for its original event-state QA and same-second/exact-ms diagnostic. A separate preregistered three-date FIFO temporal-order pilot is now running; it reuses October 7 as a method bridge and adds October 15 and 27. See [the new preregistration](EXP-0041C-MULTIDATE-FIFO-TEMPORAL-ORDER-PREREGISTRATION.md) and workflow [50468286456](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50468286456). The new FIFO categories are quantity-allocation proxies and do not convert unmatched residuals into cancellation estimates.
