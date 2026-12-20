# EXP-0056 — Stage 2 wall-event catalogue feasibility results

**Run:** [50663585634](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50663585634)  
**Commit:** `55578b3ba2cf7aea3e17812fbdf836bb00c10de2`  
**Artifact:** [exp0056-wall-events-50663585634](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50663585634/artifacts/17382726159)  
**Period:** 2026-10-01 through 2026-10-31 UTC  
**Status:** catalogue feasibility complete; forward-outcome analysis NOT STARTED.

## Execution and correction

The corrected workflow completed successfully. All steps passed: checkout, dependency installation, Python compilation, full 31-day catalogue build and artifact upload.

The correction excludes any second whose best bid is non-positive or whose best ask is not strictly above the best bid before that second enters rolling thresholds or event selection. The Stage 1 audit found 22 invalid/crossed quote seconds in the month.

The corrected catalogue contains the same 31,002 event timestamps, sides and price levels as the preliminary catalogue. The correction nevertheless changed rolling reference values for some events: q99 changed on 104 rows (maximum absolute change 10.8164 native units); history_count changed on 111 rows (maximum difference 7). Event timestamps, side-band labels, selected price and selected quantity are unchanged. Thus the correction did not change the candidate count, but it did correct the threshold/history fields and the corrected artifact supersedes the preliminary one.

## Candidate support

| Side / distance band | Events | Active dates | Median event size | Median past-only q99 |
|---|---:|---:|---:|---:|
| Bid 0–1 bps | 11,202 | 31 | 2,865.91 | 2,553.4131 |
| Ask 0–1 bps | 11,316 | 31 | 2,823.10 | 2,548.9713 |
| Bid 1–2 bps | 4,022 | 31 | 769.42 | 616.9000 |
| Ask 1–2 bps | 4,462 | 30 | 758.36 | 624.1639 |
| Bid 2–5 bps | 0 | 0 | — | — |
| Ask 2–5 bps | 0 | 0 | — | — |

Total: **31,002 candidate rows** across all 31 dates. October 1–20 contains 19,105 rows across 20 dates (development); October 21–31 contains 11,897 rows across 11 dates (diagnostic only). The 2–5 bps band has no candidates, consistent with Stage 1's finding that the 50-level book generally does not reach that far. It is not a viable event band in this archive.

## Catalogue dependence and event-episode issue

There are 31,002 unique (second, side-band) rows, but they are not 31,002 independent wall episodes or independent observations. Repeated exact-price rows occur:
- Bid 0–1: 2,822 repeated-price pairs; 474 have gaps of 5 seconds or less and 1,244 gaps of 60 seconds or less.
- Ask 0–1: 2,873 repeated-price pairs; 522 have gaps of 5 seconds or less and 1,210 gaps of 60 seconds or less.
- Bid 1–2: 643 repeated-price pairs; 243 have gaps of 5 seconds or less and 442 gaps of 60 seconds or less.
- Ask 1–2: 733 repeated-price pairs; 265 have gaps of 5 seconds or less and 483 gaps of 60 seconds or less.

These are repeated appearances of the same exact price within a side-band, not proof that the same order or owner persisted. A price can re-cross the threshold after dropping below it, or become the selected maximum again. Episode grouping and non-overlap therefore remain necessary before any inference.

## Important preregistration gap

The current implementation operationalises an event as a past-only trailing one-hour q99 crossing of the maximum single-level quantity, with at least 1,800 historical seconds and same-price consecutive-second suppression. It does **not** yet apply the preregistered minimum size relative to local band depth. The current 31,002 rows must therefore be treated as a provisional threshold-crossing catalogue, not the final preregistered wall-event sample. No forward prices or returns were read.

## Decision and next gate

**Feasibility decision:** near-touch candidate events are available in the 0–1 and 1–2 bps bands on almost every date. The 2–5 bps band is unsupported. The invalid-quote correction did not change event membership, but corrected some historical threshold values.

**Do not open forward outcomes yet.** Before outcome analysis:
1. Amend and freeze the event definition to resolve the local-band-depth requirement without using forward outcomes.
2. Add event-time local band depth and wall-size/depth ratio to the catalogue.
3. Define deterministic same-price episode grouping and globally non-overlapping event/control windows.
4. Freeze same-date/time-of-day/volatility/spread/distance/depth/aggressor-flow matching, minimum independent-date support, date-cluster inference and BH/FDR family.
5. Keep Oct 1–20 as development, Oct 21–31 diagnostic only, and November sealed.

No conclusion about rejection, traversal, replenishment, institutional behaviour or trading edge can be drawn from this feasibility catalogue. The book is anonymous and aggregated; size changes do not identify executions, cancellations, owners or intent.
