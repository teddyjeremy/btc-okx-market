# EXP-0056 — displayed-liquidity wall interaction study

**Status:** feasibility audit first; no outcome analysis until source coverage and event support are reviewed.  
**Instrument:** OKX BTC-USDT-SWAP perpetual.  
**Discovery data:** October 1–20, 2026. October 21–31 is already inspected and is diagnostic only. November remains sealed.  
**Primary decision context:** completed 5-minute bars; one-second 50-level book and source-0 trades describe intrabar mechanics.

## Research question

When an unusually large *aggregated displayed quantity at one price level* sits near the market, what happens as price approaches that level? Does the level persist, grow, contract, get consumed as price moves through, or remain while price rejects? Does aggressive source-0 flow overcome the displayed quantity?

This is a price-level interaction study, not an institution-identification or cancellation study. “Wall” is shorthand for an unusually large public displayed quantity at one price level, not a known participant's order.

## Why this is distinct from prior work

- EXP-0010 compared static 50-level and 5,000-level depth profiles; it did not track individual large price-level quantities through approach/touch/pass/reject lifecycles.
- EXP-0032/0032B tested aggregate aggressor effort, progress and top-10 depth changes, not a fixed price-level wall's lifecycle.
- EXP-0045C measured near-touch restoration after reductions around rejection events; it did not start from a pre-existing large level and follow its approach lifecycle.
- EXP-0041C FIFO work is closed. This study will not retry trade-to-book FIFO matching or call unmatched reductions cancellations.

## Stage 1 — feasibility only

Workflow downloads the 31 native OKX 50-level daily archives already stored in the HF dataset. It verifies:
- presence of all bid/ask price and quantity columns for levels 1–50;
- daily row count, unique-second coverage, duplicates, gaps and timestamp bounds;
- valid/non-crossed top quotes;
- how often both sides' 50th levels reach at least 10 bps from midpoint;
- available displayed depth by side and distance band (0–1, 1–2, 2–5, 5–10 bps);
- distribution of the largest single-level displayed quantity in each side/distance band.

This stage must not inspect any forward price outcome, compare wall events with future returns, or choose an entry/exit rule. The daily q90/q95 values are descriptive support summaries only and must not become final thresholds without a separate frozen causal design.

## Stage 2 — only if feasibility passes

Candidate wall events will be defined with a past-only rolling distribution of the largest single-level quantity within a fixed distance band and side. A wall event must be a new threshold crossing at a specific price, with a minimum price-level size relative to local band depth, not every second that the wall remains visible. The rolling reference will exclude the current observation, require a minimum history, and be calculated separately by side and distance band.

For each candidate, follow the same exact price level and market midpoint through:
1. pre-approach persistence and size changes;
2. approach (market moves closer to the level);
3. touch/near-touch;
4. rejection away from the level or traversal through it;
5. post-interaction persistence/reappearance.

Classify outcomes from price path and observed level state, not inferred intent. Keep a wall's own size changes separate from the market's total side depth. Keep source-0 aggressive trades separate from source-1 RPI.

## Controls and inference (frozen principles; exact thresholds after feasibility, before outcomes)

- Controls must be same UTC date and comparable time-of-day, prior volatility, spread, distance-to-level, baseline side depth and aggressor flow.
- Event and control timestamps and forward windows must be globally disjoint.
- Minimum independent-date support is required before inference; otherwise report descriptively and close as underpowered.
- Cluster uncertainty by UTC date and correct the full declared comparison family with BH/FDR.
- October 21–31 is diagnostic only, not a pristine holdout. No selection on it.
- No parameter variants after viewing forward outcomes.

## Required outputs for any outcome stage

- Candidate event catalogue with price-level ID (price), wall size, side, distance and past-only threshold.
- Lifecycle table: wall persistence, additions/reductions at the same price, size relative to baseline, approach speed, touch/traversal/rejection classification.
- Source-0 aggressive quantity at the exact level/side in causal time order where timestamp quality permits; same-ms ambiguity remains separate.
- Matched controls, non-overlap audit, event/date counts and coverage.
- Forward price path at 5m decision horizons plus short intrabar diagnostics.
- If a candidate survives, a separate quote-side execution replay with realistic fees, spread, delay, partial-fill and depth-walk stress.

## Interpretation limits

The feed contains anonymous aggregated displayed quantities, not individual order IDs. A displayed level can aggregate multiple participants. Quantity reductions may be executions, cancellations, amendments, repricing or feed aggregation. Same price-level recovery does not prove the same owner or iceberg replenishment. The study cannot identify institutions, market makers, stops, liquidation triggers, spoofing or intent. A static wall is not guaranteed to remain when approached; queue priority and actual fills are not observed.

No strategy is promoted from descriptive or midpoint-only outcomes. A promising wall-interaction effect must survive matched controls and realistic quote-side replay, then an untouched period.


## Stage 1 result — passed with near-touch scope only (2026-12-20)

The corrected all-50-level audit [50655859454](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50655859454) passed. Across 31 daily archives (218,720,933 raw rows), median maximum ladder reach was 0.9970 bps bid and 1.0069 bps ask; no recorded second had any level reach 10 bps. Median bid/ask level-order inversions were zero. There were 22 invalid quote seconds excluded, 7 gaps over one second and a maximum gap of 8 seconds. The earlier 5–10bp q95 values are conditional on sparse non-null level observations (available on 23 bid days / 22 ask days), not evidence of continuous outer-band coverage. Daily q95 is not an event threshold. **Decision:** proceed only to Stage 2 event-catalogue feasibility in 0–1bp and 1–2bp primary bands, with 2–5bp secondary sensitivity; 5–10bp is excluded from primary inference. Stage 2 must report event/date support and persistence only before any forward outcomes are opened. See [feasibility results](EXP-0056-WALL-FEASIBILITY-RESULTS-50655859454.md).
