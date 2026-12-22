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


## Stage 2 result — candidate catalogue feasibility complete; outcome gate remains closed (2026-12-20)

Corrected run [50663585634](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50663585634), commit `55578b3ba2cf7aea3e17812fbdf836bb00c10de2`, artifact [17382726159](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50663585634/artifacts/17382726159), passed all workflow steps. The corrected script excludes seconds with `bid_1_px <= 0` or `ask_1_px <= bid_1_px`; Stage 1 identified 22 invalid quote seconds. The corrected catalogue retains the same 31,002 event timestamps/side-bands/prices/quantities as the preliminary catalogue, while q99 changed on 104 rows (maximum 10.8164 native units) and history_count on 111 rows (maximum difference 7).

Candidate support: bid/ask 0–1 bps 11,202 / 11,316 events on 31 / 31 dates; bid/ask 1–2 bps 4,022 / 4,462 on 31 / 30 dates; 2–5 bps has zero events. Oct1–20 development has 19,105 rows; Oct21–31 diagnostic has 11,897. Repeated exact-price appearances show that rows are not independent episodes; same-price recurrence and event/control window overlap must be resolved before inference.

**Preregistration deviation / gate:** the current q99 threshold-crossing implementation does not yet enforce the preregistered minimum wall-size-to-local-band-depth condition. Therefore these 31,002 rows are a provisional catalogue only. No forward outcomes were inspected. Before outcome analysis, add event-time local band depth and size/depth ratio, freeze how that requirement is operationalised, define deterministic same-price episode grouping and global non-overlap, then freeze matching and inference. Do not use forward results to choose any of these definitions. The 2–5 bps band is unsupported in the 50-level archive and should not be widened post hoc. Full audit: [Stage 2 results](EXP-0056-WALL-EVENT-CATALOGUE-RESULTS-50663585634.md).


## Stage 3 operational freeze — local band-depth filter and episode grouping (2026-12-20; before any forward outcomes)

To close the Stage 2 preregistration gap without inspecting outcomes, the event catalogue is amended as follows:

1. For each second, side and distance band, **local band depth** is the sum of displayed quantities at all valid levels 1–50 whose prices lie inside that same side/distance band.
2. Retain a q99 threshold-crossing candidate only when the largest single-level quantity in the band is at least **10% of that same band's total displayed depth**. The denominator is same-side/same-band depth, not total book depth.
3. Group candidate appearances into one episode when side-band and exact price are identical and the gap from the previous candidate appearance is no more than **60 seconds**. Retain episode start/end, appearance count, maximum displayed size and maximum observed size/depth ratio. A gap greater than 60 seconds starts a new episode.
4. This is still a catalogue/coverage stage only. It does not inspect forward prices or choose outcomes, controls or entries. The 10% and 60-second rules are now frozen before any outcome analysis. Do not vary them after viewing outcomes.
5. Continue to treat October 1–20 as discovery, October 21–31 as previously inspected diagnostic only, and November as sealed.

The filter is an operational definition for a conspicuous single-level quantity relative to local displayed depth. It does not imply one order, one participant, ownership, intent, cancellation, execution or replenishment. The 50-level book's near-touch reach remains the scope limitation.


## Stage 3 result — local wall concentration and episode catalogue complete (2026-12-20)

Corrected workflow [50674570711](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50674570711), artifact [17387570364](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50674570711/artifacts/17387570364), completed end-to-end. The first implementation run [50674558693] failed because the outer SQL projection omitted `band_depth`; it is invalid and superseded by the corrected-head run. Canonical results are in [EXP-0056 Stage 3 report](EXP-0056-STAGE3-WALL-EPISODE-RESULTS-50674570711.md).

The frozen q99 + 10%-of-same-band-depth filter produced 31,002 candidate appearances and 27,623 same-side-band/exact-price episodes. Oct1–20 development: 19,105 appearances / 16,877 episodes. Oct21–31 diagnostic: 11,897 / 10,746. Primary bands: bid/ask 0–1bp 11,202/11,316 appearances; bid/ask 1–2bp 4,022/4,462. The 2–5bp band produced zero events. All 31 dates had at least one event. Only 2,295 episodes (8.31%) had repeated appearances within 60 seconds; median and 90th-percentile appearance count were one. The catalogue therefore contains many transient large displayed levels; it does not establish persistence or directional effect.

**Gate:** Stage 3 passes event-support feasibility. No forward outcomes were inspected in Stage 3. Next is the preregistered approach/touch/rejection/traversal lifecycle test with matched non-wall price-level controls and globally disjoint event/control forward windows. Keep Oct21–31 diagnostic only and November sealed. Do not change the 10% concentration or 60-second episode rules after outcomes. See the Stage 3 report for exact counts and limitations.


## Stage 4 outcome definitions and overlap feasibility freeze (2026-12-21; before forward outcomes)

The Stage 3 episode catalogue was audited for the maximum possible sample under a globally disjoint 60-minute outcome window. A deterministic chronological greedy selection across all side-bands retains 689 episode starts across all 31 dates (20–23 per date; 22.2 mean). This is a feasibility count only; it does not inspect forward prices. It establishes that strict 60-minute non-overlap is feasible, but it is not the final matched sample and does not establish statistical power.

Freeze the Stage 4 outcome definitions before opening forward prices:

1. **Unit:** one Stage 3 episode, timestamped at its first qualifying appearance. Keep the exact side-band and exact displayed price. Use only episodes whose start has a valid contemporaneous midpoint and whose price is on the expected side of midpoint (bid below mid; ask above mid).
2. **Touch:** first subsequent valid midpoint observation at or through the exact displayed price. A level that is no longer in the visible 50-level book before touch is labelled *not visible before touch*; this is not called a cancellation or execution.
3. **Post-touch outcome:** after touch, classify the first barrier reached within 60 minutes. Rejection = midpoint moves 1.0 bp back to the pre-touch side of the level first. Traversal = midpoint moves 1.0 bp through the level first. Neither = neither barrier reached within 60 minutes. If both barriers are crossed within the same observed second or the feed gap prevents ordering, classify ambiguous and exclude from first-passage direction counts while retaining it in the audit.
4. **Decision horizon:** report 5m, 15m, 30m and 60m midpoint returns from the episode start and from first touch, plus MFE/MAE after touch. These are descriptive path outcomes, not fills or strategy returns.
5. **Level lifecycle:** at the exact price, separately record visible/invisible state and displayed quantity before and after touch. Quantity reductions/additions are descriptive changes only; never label them cancellations, executions, replenishment by the same owner, or intent.
6. **Controls:** choose an ordinary (non-q99-crossing) same-side level from the same side-band and same UTC date, in the same 6-hour UTC block, at a timestamp with a valid quote. Match distance to midpoint, level quantity relative to same-band depth, spread, trailing realised volatility and lagged source-0 aggressor imbalance. Do not use source-1 RPI as source-0 flow. Freeze matching distance and minimum sample requirements in the implementation before outcomes are inspected.
7. **Non-overlap:** event and control forward windows, including paired windows, must be globally disjoint for the full 60-minute follow-up. Select eligible episodes chronologically and deterministically; never relax the rule to increase sample size. Report the number lost to overlap and matching failure.
8. **Inference:** compare paired event/control rejection, traversal and neither rates, and paired midpoint path outcomes. Cluster bootstrap by UTC date. Apply BH/FDR to the complete declared family of side-band × horizon × outcome comparisons. Oct21–31 remains diagnostic only; November remains sealed.

If the strict matching and non-overlap audit leaves insufficient independent dates or too few resolved touches, stop as underpowered. Do not change barriers, matching calipers, event thresholds, episode grouping or horizons after inspecting outcomes. The 689 count above is an overlap-feasibility upper bound, not a promise of 689 pairs.


### Stage 4 overlap-feasibility audit — exact reproducible counts (2026-12-21)

The canonical Stage 3 `wall_episodes.csv` artifact [17387570364](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50674570711/artifacts/17387570364) was re-read and sorted by episode start timestamp, side-band and exact price. A deterministic greedy selection retained an episode only when its start was at least 3,600 seconds after the previously retained start. Result: **689 selected episodes across 31/31 dates**. Side-band counts: bid 0–1bp 275; ask 0–1bp 245; bid 1–2bp 72; ask 1–2bp 97. The selected daily count ranges from 20 to 23 (mean 22.23). This audit checks overlap only; it does not load forward book states, price paths or outcomes. It does not account for the additional sample loss from matching or from requiring a valid touch/barrier sequence. The exact script-level selection is reproducible from the artifact with the rule above; 689 remains an upper bound, not an inferential sample.

### Stage 4 matching implementation freeze — exact covariates and caliper (2026-12-21; before outcome inspection)

To make the matching rule executable without tuning against forward outcomes, freeze the following operational details:

- A control timestamp must have a valid quote and an ordinary same-side/same-band largest single-level observation that does **not** cross that side-band's past-only rolling one-hour q99 threshold. It must also meet the same 10% local-band-depth floor, so the comparison is concentrated conspicuous walls versus non-extreme but still material displayed levels. A control cannot be a Stage 3 wall episode timestamp.
- Match within the same UTC date and same 6-hour UTC block. No replacement.
- Covariates, measured only with information available at the timestamp: (1) absolute level-to-mid distance in bps; (2) single-level quantity divided by same-side/same-band total depth; (3) quoted spread in bps; (4) trailing 5-minute realised midpoint volatility in bps, using observed valid one-second midpoint returns strictly before the timestamp; (5) trailing 5-minute source-0 signed aggressor quantity imbalance, `(buy_qty-sell_qty)/(buy_qty+sell_qty)`, using trades with `source='0'` and timestamps strictly before the book timestamp. Source-1 RPI is excluded.
- Standardise each covariate using the mean and standard deviation of eligible development-period (October 1–20 UTC) event/control-pool observations, calculated separately by side-band. Zero or non-finite standard deviation makes that side-band unmatchable; do not substitute a post-outcome scale.
- Distance is root-mean-square Euclidean distance across the five standardised covariates. Accept only a nearest control with distance **<=2.5**. Ties break by earlier control timestamp, then lower exact price. Process events chronologically; greedily choose the nearest eligible unused control whose full 60-minute window is disjoint from every already selected event/control window. Event and control windows must also be mutually disjoint. No caliper relaxation, replacement, or matching with future information.
- A candidate/control timestamp must have complete observed valid-midpoint coverage for the full 60-minute forward window, with no gap greater than two seconds. If not, it is ineligible; do not interpolate.
- Report eligible event/control pool counts, missing covariate counts, standardized match-distance distribution, matched pairs and dates, and attrition separately for missing data, matching, and global non-overlap. If the strict process yields insufficient independent dates or resolved touches, report underpowered and stop.

This caliper is a pre-outcome operational constraint, not a claim that covariate balance is guaranteed. Report each covariate's paired standardized mean difference after matching; do not retune the caliper. The matching and outcomes are midpoint-based descriptive inference only, not executable trading returns.


### Stage 4A source-coverage gate — passed (2026-12-21; before outcome analysis)

Corrected workflow [50682606253](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50682606253), artifact [17393206021](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50682606253/artifacts/17393206021), completed all steps successfully. The coverage audit selected the frozen **689** globally non-overlapping primary-band episode windows across 31/31 dates and found **684 complete 60-minute midpoint windows (99.274%)**. Five failed the strict rule (both endpoints observed and no gap >2 seconds) and are excluded. Side-band complete/selected counts: bid 0–1bp 272/275; ask 0–1bp 244/245; bid 1–2bp 70/70; ask 1–2bp 98/99. Eligible windows had a maximum gap no greater than two seconds; no interpolation was used. See [Stage 4A coverage report](EXP-0056-STAGE4A-QUOTE-COVERAGE-RESULTS-50682606253.md).

**Gate decision:** source coverage passes. This does not yet establish outcome support or statistical power. The 684 is an upper bound before initial-side geometry, touch resolution, not-visible-before-touch classification, causal covariate availability, strict matching and global event/control non-overlap. Stage 4A did not inspect forward outcomes and contains no rejection/traversal or matched-control result. Continue with the frozen outcome and matching definitions; do not retune after outcomes.


### Stage 4C matching feasibility — corrected joint-window selection (2026-12-21)

Corrected workflow [50820333425](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50820333425), commit `c91ebc1c1357317fa415cda920f7798a381125d6`, completed successfully; the separate syntax validation [50820333455](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50820333455) also passed. The earlier run [50796929733] is superseded: it globally reserved every eligible event window before attempting controls and produced only one pair, unnecessarily excluding controls for events that were never matched.

The corrected implementation jointly selects event/control pairs in chronological order. A candidate event is accepted only with a qualifying control whose 60-minute window overlaps neither a previously selected event nor control window; subsequent selected pairs are checked against both. The final independent inclusive-endpoint audit verifies event-event, event-control and control-control non-overlap.

The corrected full-month run processed all 31 October order-book archives and produced 6,936,219 full-book candidate-pool rows. Of 684 complete Stage 4A event windows, 677 passed expected-side geometry and had complete covariates. The ordinary material-level control pool contained 6,846,534 rows before covariate/coverage filtering and 6,661,942 afterward. The only missing control covariate was lagged source-0 imbalance (84,165 rows); no event covariates were missing.

**Final matched sample: 250 event/control pairs across 31/31 dates**, with 250 selected event windows and 250 selected control windows. The five paired standardized mean differences were: distance 0.0040; size/depth ratio 0.0275; spread -0.0027; trailing RV 0.0859; prior source-0 imbalance 0.0004. All 250 pairs passed the global 60-minute non-overlap audit. The fixed RMS standardized-distance caliper remained 2.5; no relaxation or replacement was used. Thus 427 of the 677 geometry/covariate-complete candidate events did not enter the matched sample, due to strict control availability and global window constraints.

**Gate decision:** Stage 4C matching feasibility passes with 250 pairs and broad date coverage. This is not a wall-effect finding. The run did not read forward outcomes. The next frozen stage is to calculate first exact-price touch, visible-before-touch status, first 1bp rejection/traversal/neither within 60 minutes, and the declared 5/15/30/60-minute midpoint path summaries for event and control windows. Retain ambiguous/gapped outcomes in the audit but exclude them from first-passage directional counts. These remain descriptive midpoint outcomes, not executable returns. Do not change the event definition, covariates, 2.5 caliper, barriers, or horizons after outcomes are opened.


## Stage 4D implementation queued (2026-12-21)

The frozen Stage 4D outcome builder is now committed as `scripts/build_exp0056_stage4d_outcomes.py`. The main EXP-0056 workflow runs it immediately after the unchanged Stage 4C matching stage and uploads `event_control_outcomes.csv` plus `metadata.json`. It consumes the canonical 250 matched pairs, extracts the observed 50-level quote paths for all 500 event/control windows, labels exact-price midpoint touch, pre-touch visibility, and first 1bp rejection/traversal/neither/ambiguous outcomes, and records 5/15/30/60-minute observed midpoint paths and displayed quantity ranges. No interpolation is used; midpoint outcomes are not fills or P&L. This is a descriptive first outcome pass; date-cluster bootstrap and BH/FDR are still required before inference or any strategy claim.

The run triggered by workflow commit `150393327720e3e0a594c54aca3200e720f6f188` is [50853157193](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50853157193). It was queued at the time this note was written. Stage 4D is not yet considered complete until the workflow finishes successfully and its output is audited. The frozen event definitions, matching caliper, date/block constraints, global non-overlap rule and October split are unchanged.


## Stage 4D completed; Stage 4E inference running (2026-12-21)

Canonical Stage 4D run [50853157193](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50853157193) completed successfully; syntax validation [50853238397](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50853238397) passed. Artifact ID: `17472386345` (294,438,991 bytes).

Frozen sample: 250 matched event/control pairs, 500 paths, all 31 October dates. Descriptive first-passage counts within 60 minutes:
- Wall events: traversal 199 (79.6%), rejection 38 (15.2%), no touch 13 (5.2%).
- Controls: traversal 182 (72.8%), rejection 56 (22.4%), no touch 12 (4.8%).
- Touches: 237 event, 238 control.
- Exact level not visible in the 50-level snapshot before touch: 175 event paths, 133 control paths.

These are unadjusted counts, not evidence of predictive edge. They do not establish cancellation or execution. The diagnostic period Oct 21–31 is kept separate; no result has been promoted.

Stage 4E reads the frozen Stage 4D artifact (without repeating the three-hour data build) and calculates paired date-cluster bootstrap intervals/p-values, then BH-adjusts the complete tested side-band × outcome/horizon family separately for development (Oct 1–20), diagnostic (Oct 21–31), and all-October descriptive summaries. Implementation: `scripts/analyse_exp0056_stage4e_inference.py`; workflow: `.github/workflows/exp0056-stage4e-inference.yml`. The first run was triggered on the initial script commit; a follow-up commit corrected the categorical pivot index handling and started a second run. The corrected run [50883678514](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50883678514) is queued/in progress. Stage 4E is not complete until that run passes and its output is reviewed.


## Stage 4E corrected paired inference — run 50900801501 (2026-12-21)

The corrected inference run [50900801501](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50900801501) completed successfully on commit `dd0dc44a4ffa0c7ac118fed6089ee644cb452fda`. It downloaded the frozen Stage 4D artifact from run 50853157193, verified its SHA-256 digest, compiled the inference script, completed 20,000 date-cluster bootstrap replicates (seed 5604), and uploaded artifact [17481516023](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50900801501/artifacts/17481516023). The p-value correction uses the null-centred bootstrap tail probability: `(count(|draw - observed| >= |observed|) + 1) / (B + 1)`; earlier Stage 4E runs with the incorrect tail calculation are superseded and must not be cited as inferential results.

Sample: 250 matched pairs / 500 windows. The complete family has 56 tests in each period, with BH applied separately within development (Oct 1–20), diagnostic (Oct 21–31), and all-October descriptive results. BH q<0.05 counts: development 7/56; diagnostic 0/56; all October 10/56. Development discoveries are confined to ask-side bands and cluster around two patterns: ask 1–2bp has positive paired midpoint start/touch returns and post-touch MFE (for example, 5m start return +8.09bp, q=.0126; 30m start return +19.73bp, q=.0126; post-touch MFE +21.83bp, q=.0196); ask 0–1bp has greater first-passage traversal (+19.64 percentage points; 56 pairs, 19 dates; q=.0208) and positive 15m start return (+5.75bp; q=.0208). These correlated outcomes reuse events and are not independent discoveries.

The later diagnostic period has no BH-significant result. Ask 0–1bp traversal is directionally positive (+18.18pp; 33 pairs, 11 dates; q=.2406); conditional traversal among pairs where both paths resolved is +16.67pp (30 pairs, 11 dates; q=.1267). The direction is similar, but multiplicity-adjusted evidence does not reproduce. This is a discovery/diagnostic inconsistency, not validation.

Across all October, 10/56 tests pass BH, including ask 0–1bp traversal +19.10pp (89 pairs, 30 dates; 89.89% event vs 70.79% control; 95% date-cluster interval +9.57 to +28.41pp; q=.0056) and lower rejection (-12.36pp; q=.0456). Ask 1–2bp path outcomes also show positive paired midpoint differences, e.g. 30m start return +16.06bp (33 pairs, 18 dates; q=.0252) and post-touch MFE +21.27bp (q=.0056). All-October combines discovery and diagnostic dates and is descriptive, not independent validation. Ask 1–2bp support is sparse (33 pairs overall; only 8 diagnostic pairs).

**Decision: no strategy promotion.** The discovery-period pattern is consistent with conspicuous ask-side displayed levels being traversed more often and followed by positive midpoint movement versus matched ordinary levels, but the diagnostic slice has zero BH survivors. The ask-side association is a research lead only. These are midpoint path outcomes, not executable fills or net P&L; no queue, fill probability, latency, partial-fill or full transaction-cost replay was performed. A wall's disappearance remains “not visible”, not proven cancellation or execution. No inference about owner identity, institutional activity, spoofing, stops or intent is permitted. Do not retune the event definition, matching, horizons or bands on the diagnostic dates. Next, if pursued, test a single frozen ask-side mechanism on genuinely untouched data with quote-side execution replay; otherwise close this as a non-promoted discovery.
