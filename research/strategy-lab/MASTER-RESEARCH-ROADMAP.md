# Master Research Inventory and Chronological Continuation Roadmap

**Last reconciled:** 2026-12-17 UTC  
**Repository:** `teddyjeremy/btc-okx-market`  
**Dataset:** `ndeda/btc-okx-market-data`  
**Instrument:** OKX BTC-USDT-SWAP  
**Discovery window:** 2026-10-01 through 2026-10-31 UTC only  
**Validation policy:** November is reserved for frozen-rule validation; do not use it for October discovery or parameter selection.

This document is the navigation and continuation index. The detailed numerical results, run IDs, code commits, reports and corrections remain in the linked experiment register and individual reports. Update this inventory whenever an experiment is started, completed, corrected, rejected, blocked or superseded.

## 1. Status definitions

- **COMPLETE — diagnostic / no promotion:** the defined experiment ran and its conclusion is recorded. This does not mean it found a profitable edge.
- **COMPLETE — candidate only:** a measured relationship merits a different, pre-registered follow-up, but is not a validated strategy.
- **PARTIAL:** the broad research question has useful evidence, but important components, coverage or tests remain.
- **BLOCKED / NOT EXECUTED:** code or a plan exists, but the required source-data run or artifact is missing or failed.
- **NOT STARTED:** no completed empirical test of that question is recorded.
- **SUPERSEDED / CORRECTED:** retain the old run in the audit trail, but use the named corrected version for conclusions.

A failed workflow is not a completed market experiment. A successful code-validation job is not a successful market-data replay.

## 2. Project-wide foundations completed

### Data acquisition and provenance
- Built the OKX-native archive and REST-statistics collection workflows and stored the October data in the Hugging Face dataset so research does not depend on the laptop remaining online.
- Collected raw archive families including trades, 1m candles, 50/400/5000-level L2 books and available REST statistics.
- Built coverage and integrity checks, archive manifests and experiment-specific data-quality audits.
- Retained native exchange quantities and source distinctions; did not invent missing observations.
- The October archive inventory contains approximately 26.98–26.99 GB across 127 files.
- Raw trades: 72,065,031 total rows; 71,415,306 in October, 649,725 pre-window, no post-window rows. The final eight UTC hours of October 31 are missing; absence is not zero activity.
- 50-level order book: 218,720,933 rows; exchange-time ordering/gap audits performed.
- 400/5000-level archives are TAR.GZ archives with NDJSON `.data` members.
- Mark/index: 44,640 one-minute observations; funding: 93 observations.
- Hourly OI starts October 13 15:00 UTC (441 observations, about 59.3% of the month). Daily OI 31/31 days.
- Hourly account long/short, top-trader account and top-trader position ratios start October 13 16:00 UTC (about 58.5% of the month); daily series 31/31.
- Hourly taker-volume series starts October 13 15:00 UTC. Do not extrapolate hourly coverage to the first 12 days.
- No dedicated historical liquidation feed is present. Liquidation-related analysis must use clearly labelled proxies.
- RPI trade source 1 is separate from normal source 0; do not merge them for normal aggressive-flow matching without an explicit reason.
- October 21–31 has already been inspected in earlier work. It is not an untouched holdout.
- A November 1–December 15 archive availability listing audit was done (run 49858895128, artifact 17027478837, report `research/data-quality/OKX-ARCHIVE-AUDIT-NOV01-DEC15-2026.md`, commit `eb197cbc5ed3cd3d743b3eb095b525c471697bb`). This was a listing/availability audit, not full payload/schema validation and not November strategy validation.

### Research timing and strategy constraints
- 5m is the primary decision timeframe; 1m and event/second data explain within-bar behaviour; completed 15m/1h/4h candles provide context.
- Intended trade duration is roughly 1 minute to 3 hours; this is not second-flip scalping.
- All timestamps UTC. Use exchange event time and strictly backward/as-of joins.
- Preserve gaps and partial coverage. Never fill missing intervals as zero activity or treat partial OI/positioning as full-month data.
- Every result must separate observation, interpretation, hypothesis and executable strategy evidence.
- Public aggregate data cannot identify actual institutions, market makers or individual traders, nor prove intent.
- L2 is aggregated displayed liquidity: no owner/order IDs; reductions are not automatically cancellations; increases are not proof of same-order replenishment; hidden/iceberg liquidity is not fully visible.
- No direct historical liquidation feed. Use proxies only, labelled as such.
- Native quantities are not silently converted into BTC/USD.
- Strategy status remains V0.0: no validated long or short rule; no live bot authorised.

## 3. Chronological experiment inventory

The IDs below are preserved as recorded in the experiment register. When IDs were skipped or a family has multiple versions, do not renumber them; follow the exact report/run links in `experiment-register.md`.

### Foundation: price formation, flow and first 5m strategy tests

| Work / experiment | Status | What was done / conclusion |
|---|---|---|
| Q1 price formation report | COMPLETE | Detailed report on how BTC perpetual price forms from aggressive trades, passive liquidity, spread, depth and price response. Q1 report was produced as a substantial report with charts/examples. |
| Q1.2 aggressive buying/selling | COMPLETE — descriptive | Taker-flow imbalance has a positive but modest association with forward midpoint return; the measured association weakens from about +0.05710 at 1s to +0.02070 at 60s. Thinner opposing displayed depth is associated with larger 5s moves. Not causal proof or a strategy. |
| EXP-0001 / Q3 persistent flow | COMPLETE — diagnostic | Compared directional flow definitions and short horizons. Persistent signed flow showed larger initial response than isolated flow (+0.1346 vs +0.0503 bps in the reported comparison); response/acceleration behaviour is asymmetric. This is not a 5m complete-trade strategy. |
| EXP-0002 5m structure and flow discovery | PARTIAL / artifact status to reconcile | Defined completed-5m feature-conditioned forward outcome scan from 1m to 3h. Register still says corrected workflow artifact pending; verify before relying on its outputs. |
| EXP-0003 multi-timeframe contribution | COMPLETE — no promotion | Compared 5m baseline with 1m, 15m and 1h alignment. Results were regime/period dependent; later October was already inspected. |
| EXP-0004 expanded multi-timeframe ablation | COMPLETE — no promotion | Added 1m flow/path and 15m/1h trend alignment. Some later short results improved while development was negative. Multiple-testing and split dependence; no rule promoted. |
| EXP-0005 1h regime × 5m momentum | COMPLETE — no promotion | Nine completed-1h trend/volatility regimes and 5m momentum quintiles. Some gross midpoint combinations positive in both October segments, but not executable proof; 71 observations without completed 1h regime excluded. |
| EXP-0006 / 0006R complete-trade replay | COMPLETE — candidate rejected for promotion | Non-overlapping replay with spread crossing, stop/target/time exits and cost stress; corrected final-1m ablation. Candidate A had positive small-sample outcomes in some cells, but uncertainty, prior inspection, fees/funding/queue/impact and sample limitations prevent promotion. Correction: earlier “1m path” label actually used the completed 5m return; corrected final-1m tests did not establish robust incremental value. |
| EXP-0007 liquidity/derivatives context | PARTIAL as a broad question; first enrichments complete | Joined 1–50-level book features, OI, account/top-trader ratios, taker volume, mark/index, funding and flow. Corrected prior-second alignment and final-1m labels. Hourly derivatives are partial from Oct13. 400/5000 depth and event-level liquidity behaviour were follow-ups. No feature promoted. |
| EXP-0008 price/OI/positioning quadrants | COMPLETE — candidate only | Lagged price/OI and account/top-trader ratio changes tested. 24h price-down/OI-up state had positive small-sample Candidate A outcomes; 1h quadrants reversed across periods. No promotion. |
| EXP-0009 integrated mechanism synthesis | COMPLETE — synthesis only | Combined flow persistence, opposing depth, multi-timeframe context and derivatives positioning; identified continuation/liquidity-vacuum, absorption/reversal and sweep/reclaim as mechanisms for controlled testing. No combined mechanism validated. |
| EXP-0009A frozen Candidate A context diagnostic | COMPLETE — no feature promoted | 40 unique entries; no liquidity, flow, OI, positioning, basis or funding feature showed sufficiently stable incremental evidence. Small sample and partial coverage. |

### Order-book depth, indicator screening and execution realism

| Work / experiment | Status | What was done / conclusion |
|---|---|---|
| EXP-0010 full-depth comparison | COMPLETE — diagnostic | Compared 50/400/5000-level depth. 5000-level depth represented roughly 15× liquidity within 10bps versus first 50 levels; 400-level imbalance correlations flipped. Static depth/imbalance is definition-sensitive and unreliable alone. |
| EXP-0011 absorption / trade-book matching | COMPLETE — exploratory | 40 Candidate A events; scanned 72m raw trades; about 68.62% normal-source volume matched at same second/price under the initial method. Residual is ambiguous, not cancellation proof. |
| EXP-0014 full-market panel | COMPLETE — dataset/features | Built multi-timeframe panel: 8,800 5m rows, 641 features; 1m 44,127; 15m 2,913; 1h 705; 4h 153. OI/positioning coverage limitations and 2bps stress limitations recorded. |
| EXP-0015 broad indicator screen | COMPLETE — no promotion | Screened 520 indicator/features across 1m–4h and 1–180m outcomes. Some volatility/context/position-ratio divergence associations appeared, but broad multiple-testing risk; no strategy. |
| EXP-0016 conditional volatility/trend tests | COMPLETE — correction required / no promotion | Conditional cells and incremental feature gradients; uncovered a material 1h volatility feature construction/coverage issue that led to corrected EXP-0017. Use corrected lineage, not the flawed feature version. |
| EXP-0017 corrected conditional tests | COMPLETE — candidate only | High-coverage 5m-derived 1h/4h context, 144 base cells and 1,412 feature gradients. A short 60m lead was carried forward, not accepted as an edge. |
| EXP-0018 frozen short replay | COMPLETE — rejected for promotion | Non-overlapping short replay, time exits, stop/target and fee stress. Development confidence intervals crossed zero; no robust stop/target rule. |
| EXP-0019 static 5000-level book-walk | COMPLETE — execution diagnostic | Exact entry/exit book reconstruction and native-quantity sweeps. Static sweep does not model queue, evolving book, hidden liquidity, partial fills or funding. No strategy promotion. |
| EXP-0020 conventional indicators | COMPLETE — no promotion | Screened 395 technical indicator features, 6,374 market-wide tests and 2,457 conditional buckets. Median absolute associations were tiny; OBV/ATR were discovery candidates only. |
| EXP-0021 OBV/ATR short ablation | COMPLETE — no promotion | Tested OBV and ATR filters against frozen short state; bootstrap intervals included zero; no incremental edge. |
| EXP-0022 exact full-depth execution audit | COMPLETE — diagnostic | 2,678,400 book records, 2,976 snapshots, 2,675,424 updates, 998 event states; execution-cost sensitivity. No promoted rule; static-snapshot limitations remain. |
| EXP-0023A/B trade-print profiles | COMPLETE — feature construction | Audited source0/RPI source1, built exact-price causal POC/VAH/VAL and profile features; 8,800 5m rows, 392 profile columns; causal completed-minute windows. |
| EXP-0024 / EXP-0024A behavioural event catalogue | COMPLETE — catalogue; strategy question partial | Created full-market event families: sweeps/reclaims, failed breakouts, high effort/weak progress, depth withdrawal/replenishment, price/OI quadrants and positioning divergence. This is an event catalogue, not player identity or a proven trade. |

### Profile interaction, absorption and liquidity behaviour

| Work / experiment | Status | What was done / conclusion |
|---|---|---|
| EXP-0025A profile interaction | COMPLETE — no promotion | Causal profile touch/interactions unstable; broad effects small. |
| EXP-0025B sweep/reclaim structural replay | COMPLETE — rejected | Prior-low sweep/reclaim long configurations with structural stops and profile objectives were negative. |
| EXP-0025C wait/confirmation replay | COMPLETE — rejected | Waiting for acceptance or retest after sweep/reclaim did not rescue the tested setup. |
| EXP-0026A absorption event study | COMPLETE — diagnostic | High effort/weak progress/opposing depth setups identified; candidate counts and confirmations measured; forward midpoint outcomes only, not executable trades. |
| EXP-0026B matched-control absorption test | COMPLETE — inconclusive | Compared confirmed and unconfirmed setups. Some later differences appeared, but uncertainty crossed zero / unstable. |
| EXP-0026C one-second absorption replay | COMPLETE — rejected | Structural stop/profile objective/trailing replay. Net results deteriorated under costs; payoff ratio poor; no promotion. |
| EXP-0027A liquidity contraction | COMPLETE — no edge | 18,203 contraction events; high share of top-10 depth contractions, but recovery ratio denominator issue and no useful directional separation. Not evidence of market-maker withdrawal or stop hunting. |
| EXP-0028 participant-behaviour plan | PARTIAL / plan lineage | Participant-behaviour programme was proposed; do not mark the player-identification objective complete based on a plan. Confirm exact plan document and map it to EXP-0029 onward. |

### Participant proxies, indicator-reference behaviour and market regimes

| Work / experiment | Status | What was done / conclusion |
|---|---|---|
| EXP-0029 participant footprint plan | COMPLETE as plan; experiments follow | Defined hypotheses for liquidity providers/market makers, institutional execution, large directional traders, arbitrage/basis and leveraged crowd. Aggregate footprints only; no identities. |
| EXP-0029A quiet position-building matched controls | COMPLETE — no replicated edge | Quiet-building proxy tested against matched controls; development effects negative and later unstable. |
| EXP-0030A indicator/reference event catalogue | COMPLETE — catalogue | Built 58,629 indicator/reference labels; corrected pivot forward-fill, UTC boundaries and Stochastic smoothing. Labels are potential watched references, not proof traders used them. |
| EXP-0030B matched reference/participant footprint study | COMPLETE — exploratory | 34,436 episodes, 70,472 matched pairs, 7,026 unique matched timestamps; broad profile-touch effects small, source0 dominant, RPI sparse; no participant identity inference. |
| EXP-0030C exact top-book profile-touch replay | COMPLETE — no promotion | Broad target/trailing configurations near zero before fees and negative with costs. |
| EXP-0031A market-regime/large-move/participant catalogue | COMPLETE — descriptive | Built and deduplicated market regime, large-move and aggregate participant-proxy catalogue. Descriptive only. |
| EXP-0031B matched controls | COMPLETE — no promotion | Small subgroups mixed/reversed; no replicated participant-behaviour edge. |
| EXP-0032 aggressor effort × price progress × opposing depth | COMPLETE — no robust effect | 409 timestamps, 16 mutually exclusive groups, 2,504 matched event/control outcome rows. No comparison survived BH FDR 5%; no family promoted. |
| EXP-0033A/B reference timing | COMPLETE — correction/supersession | Preliminary integrated reference/participant study superseded for event timing; frozen prior-bar reference rerun completed. Use corrected frozen prior-bar version. |
| EXP-0034 same-reference pre-distance matched sequence | COMPLETE / inspect detailed report before reuse | Same-reference pre-distance sequence study recorded; retain exact method and conclusion in experiment register; do not silently reuse an older event-time definition. |
| EXP-0035 failed profile reclaim counter-side replay | COMPLETE — rejected | Corrected exact-quote replay: all 32 development configurations negative at 1bps fee/side + 1bps slippage; only 6/32 later positive small; at 2bps all negative. Retire this exact family unless hypothesis materially changes. |
| EXP-0036 funding cashflow audit | COMPLETE — diagnostic | 93 funding records; 210/6,921 trades crossed settlement (3.03%); mean cashflow about -0.0788bps. Funding small relative to execution losses in EXP-0035. |
| EXP-0037 hourly positioning × price/OI quadrants | COMPLETE — no promotion | 737 hourly samples, 480 development / 257 later; hourly OI/ratios only 432 observations (58.62%), starting Oct13 17:00 in aligned sample. Price-up/OI-up and price-down/OI-down outcomes changed between periods. No promotion. |
| EXP-0038 lagged positioning × 5m flow/depth/acceptance | COMPLETE — no robust replicated rule | 8,800 5m rows; 1,076 high/extreme-flow events; 1,031 matched; 8,042 outcome rows. OI/ratio fields cover 5,151 5m rows (58.53%) with conservative 1h lag. Subgroups fragmented and sign-changing; no promotion. |
| EXP-0039 / 0039B dynamic flow exit | COMPLETE — no promotion | Paired exit ablation on identical 792-trade cohorts. Trailing improved mean only +0.242bps with CI including zero; flow invalidation fired rarely; costs made all variants negative. |
| EXP-0040 gross displayed L2 additions/reductions | COMPLETE — accounting diagnostic | 2,678,400 one-second book states; 55,772 large displayed quantity add/reduce events; 278,850 forward outcomes. All 20 event/horizon combinations negative after estimated crossing +2bps stress. Gross changes are not cancellations, inventory or participant behaviour. Monthly/daily gross accounting reconciled. |
| EXP-0041A aggregate pressure × L2 response | COMPLETE — invalid inference / no promotion | Initial split and bootstrap inference flawed; corrected audit invalidated significance. Keep correction as a warning; no findings promoted. |
| EXP-0041B disjoint aggregate liquidity states | COMPLETE — no robust edge | 2,649,552 joined seconds (98.9229% overlap); 72,052 events, 627,048 outcomes. 99.8723% states mixed; long windows heavily overlap/contaminate controls. Exploratory short-horizon differences only; no robust inference or strategy. |
| EXP-0041C raw price-level trade matching | BLOCKED after latest pilot failure | Stage1 book replay succeeded on 2026-10-07 and produced a 162,254,900-byte artifact. Stage2 trade matching failed with DuckDB OutOfMemoryException at 5.5GiB/5.5GiB while executing COPY. No match totals, replenishment, cancellation estimate, participant inference or edge. See latest run 50040351715. |

## 4. Current running / blocked status at last reconciliation

**No Actions workflow was observed still running at the time this inventory was written.**

### EXP-0041C latest run
- Latest manual run: [50040351715](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50040351715), dispatch date 2026-10-07.
- Validation job: success.
- Stage1 replay: success; book-stage artifact uploaded (162,254,900 bytes).
- Stage2 matching: failed due DuckDB memory exhaustion (5.5GiB limit) during the COPY query.
- No matching artifact was created; upload step warned that `results/` was absent.
- This is a resource/query execution failure, not a negative market result. Do not rerun unchanged.
- Next engineering task: redesign stage2 as a genuinely bounded-memory streaming/chunked join or partitioned DuckDB process, write intermediate outputs incrementally, set thread/memory/spill controls appropriately, and add a regression/scale test. Preserve exact Decimal accounting, no-reuse grain, snapshot_reset exclusion, source0-only matching and timestamp guards.
- Stage1 need not be rerun if its artifact remains accessible and valid; the matching workflow can be separated/re-dispatched against the saved stage artifact if implementation permits.

Earlier EXP-0041C attempts are all retained in the register:
- Attempt 1/2 failures; attempt 4 runner cancellation after replay; attempt 5 runner shutdown after replay with no artifact.
- Staged implementation was then built.
- Synthetic validation was corrected through multiple test-lifecycle fixes. Latest push validation run [50037788807](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50037788807) passed compilation, no-reuse regression, exact fractional Decimal sum and millisecond-boundary assertions. Replay/matching were skipped on that push run.
- The manual run 50040351715 now proves Stage1 succeeds but Stage2 needs a memory-safe redesign.

## 5. Player-behaviour research: what is done versus not done

### Completed evidence / proxies
- Persistent aggressive flow and price response.
- Aggressive effort versus price progress and opposing displayed depth.
- Top-of-book / multi-level displayed liquidity additions and reductions.
- Price/OI and aggregate account/top-trader positioning quadrants, with explicit partial coverage.
- Quiet position-building proxy and matched controls.
- Indicator/reference event catalogue and reactions around profile/reference levels.
- Failed breakout, sweep/reclaim, absorption and liquidity-contraction event catalogues.
- Matched-control studies for several event families.

### Still not established
- Actual player identities: unavailable from public aggregate data.
- Confirmed market-maker inventory or intent.
- Actual order-level cancellations versus executions/amendments.
- Hidden/iceberg order identification.
- Reliable institutional execution footprints.
- Reliable retail/crowd identity or indicator usage.
- Direct stop-loss placement or actual stop clusters.
- Direct historical liquidation events.
- Causal proof that a given group was trapped or forced to exit.

### Remaining player-behaviour hypotheses to test
1. Passive liquidity provision, replenishment-consistent response and absorption after aggressive trades.
2. Liquidity withdrawal before/after initiative, separating executed reductions from ambiguous residual.
3. Large-order execution / quiet accumulation-distribution proxies with strict matched controls.
4. Momentum/breakout crowd late entry and failure, using reference levels plus actual subsequent flow.
5. Leveraged-crowd stress proxies: OI changes, positioning ratios, mark/index basis, funding and extreme price moves; never label proxy as actual liquidation.
6. Arbitrage/basis/hedging footprints from mark-index premium, funding and cross-series timing.
7. Time-of-day and regime dependence for each behavioural family.
8. Behavioural transitions: passive absorption → liquidity depletion → initiative / continuation, or failed initiative → reversal.
9. Compare each event to controls with disjoint event/control windows, day-cluster uncertainty and multiple-testing correction.

## 6. Indicator behaviour: completed screening versus unfinished psychology

### Completed
- Broad 520-feature indicator screen (EXP-0015).
- 395-feature conventional indicator family screen, 6,374 market-wide tests and 2,457 conditional buckets (EXP-0020).
- OBV/ATR incremental ablations and full-depth replay (EXP-0021/0022); no promotion.
- Causal volume-profile construction and interaction studies (EXP-0023, 0025A, 0030B/C).
- Indicator/reference label catalogue of 58,629 labels (EXP-0030A).
- Indicator/reference touch and matched-footprint study (EXP-0030B).
- Exact quote profile-touch replay (EXP-0030C), negative/near-zero after costs.

### Not complete
The above are feature screens and reference-reaction studies. They do **not** finish the user's intended question: how traders who watch indicators behave, where they enter/exit, how they become trapped, and whether their predictable reactions can be exploited.

Still-needed behavioural work:
- RSI / Stochastic: oversold/overbought crowding, repeated signals, divergence, late entry and reversal.
- MACD / moving averages: crossover/confirmation chasing, trend-following entry lag, failed continuation.
- Bollinger / Keltner / Donchian: band fade versus breakout crowd, volatility expansion, false breaks.
- VWAP: reclaim/rejection, repeated crossings, acceptance and crowd reaction.
- ATR: volatility expansion/contraction and stop-distance/position-sizing proxies; do not claim actual stop locations.
- OBV / volume / CVD: apparent accumulation/distribution versus actual aggressive flow and opposing liquidity.
- Support/resistance, pivots, round numbers, prior-day/week highs/lows: repeated tests, breakout attempts, failed breaks and post-failure flow.
- Multi-indicator agreement/disagreement: when indicator consensus conflicts with OI, flow, book liquidity or price acceptance.
- Multi-timeframe agreement/disagreement: completed 5m/15m/1h/4h references only.
- For each family, estimate whether reaction clusters at reference levels, whether there is excess flow/volatility, how price behaves before/after, and whether a counter-side or continuation trade survives costs.
- Do not infer actual trader usage from a calculated indicator label alone. Call it a *candidate watched-reference proxy* until observable reaction evidence supports it.

## 7. Not-started / not-finished work queue

### Data and measurement
- Complete EXP-0041C source-0 price-level matching for more October days after a memory-safe pilot passes; quantify matched execution reductions and ambiguous residual without calling residual cancellations.
- Expand the matched price-level study across all October days only after pilot QA and bounded-memory proof.
- Build an explicit order-book event ledger with additions, reductions, executions matched at same second/price, exact-ms matches, residual ambiguity, spread/best-level changes and replenishment-consistent patterns.
- Re-audit all daily coverage and missing windows before every expanded run.
- Verify exact schema and timestamp units for every source before using it.

### Participant behaviour
- Complete a systematic player-proxy matrix across passive liquidity, aggressive directional flow, large execution, crowd/leveraged positioning, basis/arbitrage and hedging.
- Add time-of-day and market-regime stratification without overfitting.
- Build transition studies that track sequences, not isolated labels.
- Use disjoint event/control windows and multiple-testing correction.

### Indicator psychology
- Run the behavioural studies listed in Section 6, grouped by indicator family and shared reference levels.
- Reconstruct likely late entries and failed signals using only public observable data.
- Compare indicator-only references with flow/OI/book context to identify when indicator followers may be vulnerable.
- Record hypotheses that fail so they are not repeated.

### Strategy research
- No current validated long or short strategy.
- Revisit no previously rejected family without a materially different, pre-registered mechanism.
- Develop only a small number of rules from replicated behaviour; long and short rules may differ.
- Complete dynamic structural/behavioural stops, partial take-profit, causal trailing and invalidation tests; no fixed time exit as the core strategy.
- Include actual fee assumptions where available, spread, slippage, funding, execution delay, queue/partial-fill limitations and cost stress.
- Keep October discovery separate from November frozen-rule validation. The October 21–31 segment has already been inspected and is not a clean holdout.
- Do not build or deploy a bot until complete strategy rules pass validation.

## 8. Efficient chronological batch plan

Group related work into batches that share data preparation and avoid repeatedly scanning the 27GB archive.

### Batch 0 — unblock and finish the current engineering pilot
1. Diagnose Stage2 DuckDB OOM using run 50040351715.
2. Redesign matching for bounded memory (partition by UTC second ranges or time chunks; persist intermediate matched aggregates; avoid one giant in-memory COPY).
3. Add stress fixture approximating a full day and assert exact Decimal totals, no volume reuse, snapshot reset exclusion, source0 filter, timestamp boundary correctness and deterministic resume.
4. Rerun October 7 only. Audit artifact and coverage before expanding.
5. If pilot passes, run a small spread of dates covering different market regimes before all 31 days.

### Batch 1 — order-book and participant footprints
1. Expand exact price-level trade/reduction matching for approved pilot days.
2. Measure matched reduction fraction, residual ambiguous fraction, additions, and replenishment-consistent events.
3. Build passive-liquidity absorption / withdrawal / initiative transitions.
4. Match each event family to controls using disjoint timestamps and forward windows.
5. Report results by 5m context, 1m sequence, UTC time-of-day and regime.
6. Do not call any residual cancellation, spoofing, market-maker action or institutional order.

### Batch 2 — player behaviour and derivatives context
1. Reconcile price, OI, account ratio, top-trader account ratio, top-trader position ratio, taker volume, mark/index basis and funding.
2. Respect hourly availability from Oct13 and 1h lag; use daily series for full-month context only at daily resolution.
3. Test position-building, closing, crowding and forced-flow proxies with matched controls.
4. Study late-entry/trapped-trader hypotheses after large moves, breakout failures and liquidity transitions.
5. Include liquidation proxies but explicitly state that there is no direct liquidation history.
6. Keep each player label probabilistic: "consistent with", not identity or intent.

### Batch 3 — indicator psychology, grouped by families
1. Trend-following references: moving averages, MACD, ADX.
2. Oscillator references: RSI, Stochastic, CCI, Williams %R.
3. Volatility/breakout references: Bollinger, Keltner, Donchian, ATR.
4. Volume/flow references: OBV, MFI, VWAP, CVD/delta.
5. Price memory references: POC/VAH/VAL, pivots, round numbers, prior highs/lows.
6. Multi-indicator and multi-timeframe agreement/disagreement.
7. For each, measure reference approach, touch, rejection, acceptance, flow response, crowding proxy, late-entry adverse excursion and post-failure opposite flow.
8. Use one shared causal feature/event panel so the same raw data is not reprocessed for every indicator.

### Batch 4 — cross-family transition model and opportunity discovery
1. Join the best-supported player proxies, indicator references, flow, book liquidity and OI in one causal 5m event panel.
2. Identify transitions such as breakout attempt → absorption → failure, or absorption → depletion → continuation.
3. Compare with matched controls and correct for multiple comparisons.
4. Keep only replicated event families; reject unstable families.
5. Pre-register candidate long and short rules separately.

### Batch 5 — complete trade management and validation preparation
1. Replay entries at next available executable bid/ask with delay.
2. Test structural stop, behavioural invalidation, dynamic trailing, partial profit and liquidity/profile objectives.
3. Compare exit policies on identical trade cohorts.
4. Include fees, spread, slippage, funding, missing ticks and ambiguous intrabar ordering.
5. Freeze October-discovered rules and thresholds; do not continue tuning on November.
6. Run the frozen rules on November as independent validation; if not sufficient, collect later unseen data.

## 9. How to continue in future sessions

At the start of each continuation:
1. Read this master roadmap and `research/strategy-lab/experiment-register.md`.
2. Check current GitHub Actions runs and latest artifacts; never assume a workflow is still running based on an earlier message.
3. Resume from the earliest BLOCKED or PARTIAL item in the batch plan.
4. Batch multiple related analyses only when they share validated inputs and one reproducible run.
5. Before running, record the hypothesis, exact event definitions, coverage, exclusions and success/failure criteria.
6. After running, update the experiment register and this roadmap in the same work cycle.
7. Record failed attempts, code corrections, superseded runs and rejected hypotheses.
8. Do not repeat an experiment just because a new conversation starts.

## 10. Current next action

**Start with Batch 0, not another indicator screen:** fix EXP-0041C Stage2 memory use and rerun the October 7 pilot. The latest run shows Stage1 completed and Stage2 exhausted the 5.5GiB runner memory limit. No price-level matching result exists yet.

## 11. EXP-0041C bounded-memory redesign — 2026-12-17

- Audited the actual failed Stage2 job log from run [50040351715](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50040351715). The one-shot DuckDB COPY query failed with an OutOfMemoryException at 5.5 GiB / 5.5 GiB. Stage1 replay and artifact upload had succeeded; no matching result artifact existed. This is an engineering failure, not a market observation.
- Reworked `scripts/match_exp0041c_trades_stage.py` to stream-partition staged live book updates and the monthly source-0 trade archive into 24 UTC-hour chunks, then process one hour at a time. DuckDB now uses one thread, a 3 GiB memory limit, disabled insertion-order preservation and disk-backed temporary storage. Each hour writes an independently auditable compressed result part; final summaries aggregate the parts.
- Removed the unused pandas dependency from the matching workflow. Added UTC-hour partition-boundary regression coverage while retaining no-volume-reuse, exact Decimal precision and millisecond-boundary checks.
- Code commits: matcher [19cbdca](https://github.com/teddyjeremy/btc-okx-market/commit/19cbdca108fa50d0d5ed6c00ff236351bf3653be), workflow [7e35adc](https://github.com/teddyjeremy/btc-okx-market/commit/7e35adc2d842dfc402e72bf6a9917ec349e6d733), regression [0d6e2b0](https://github.com/teddyjeremy/btc-okx-market/commit/0d6e2b0f1c24b264a9c9057ecf7e0965451684d6).
- Validation run [50045486641](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50045486641) passed: Python compilation and all synthetic regression checks. Because this was a push event, replay and matching were skipped.
- **Current status: BLOCKED pending source-data rerun.** The hourly partitioning redesign has not yet been exercised against October 7 source data. Do not claim a match ratio, cancellation estimate, replenishment finding, player inference or trading edge.
- Next: manually dispatch the staged workflow for 2026-10-07. Audit hourly row counts, all 24 hours, exact/same-second matching totals, Decimal totals, midpoint joins, artifact completeness and memory use. Only after the pilot passes should a small set of additional October dates be selected, then all October days considered.

## 12. Immediate continuation queue

1. Complete the October 7 EXP-0041C source-data pilot with the hourly matcher.
2. If it passes, select several dates across distinct October market conditions and run the same audited pipeline.
3. Build the exact-price liquidity event ledger: matched executions, ambiguous residual, additions, replenishment-consistent changes and price response.
4. Join event sequences to 5m context, partial hourly OI/positioning (with strict coverage and lag), taker flow, mark/index basis and funding.
5. Run player-proxy transition studies with disjoint event/control windows and day-cluster uncertainty.
6. Run indicator-psychology families using one shared causal panel: trend/crossover, oscillators, volatility/breakout, VWAP/volume-flow and price-memory references.
7. Combine only the strongest replicated behaviours; then test structural invalidation and dynamic exits on identical trade cohorts.
8. Freeze any October-discovered candidate before November validation. No live bot until validation succeeds.


## 13. EXP-0041C follow-up — VARCHAR timestamp binding defect (2026-12-17)

- Latest manual run [50048814660](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50048814660): Stage1 succeeded and uploaded its book artifact; Stage2 failed when DuckDB evaluated integer division on a CSV timestamp column read as VARCHAR (`all_varchar=true`). This is a code/schema binding defect, not an order-book or market finding.
- Fixed the SQL to cast the timestamp to BIGINT before integer division: [commit 3c88089](https://github.com/teddyjeremy/btc-okx-market/commit/3c88089d00244a4b1f2f1330198aa555270f6b50).
- Added a production-shaped VARCHAR timestamp regression: [commit 22ebce0](https://github.com/teddyjeremy/btc-okx-market/commit/22ebce0e2b39bb5af8aded5356ee9d80e70a8d6a).
- Validation runs [50053331589](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50053331589) and [50053338076](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50053338076) were queued at documentation time; check outcomes before dispatching again.
- **Status: BLOCKED pending validation and another October 7 source-data matching run.** No empirical matching outputs exist.
- Next action order: (1) inspect both push-run results; (2) fix any validation defect; (3) rerun October 7; (4) QA all 24 UTC-hour partitions and accounting; (5) only then select additional October dates; (6) resume Batch 1 liquidity/player-footprint research.


- Validation run [50053338076](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50053338076) passed on the updated branch. Its logs explicitly confirm the production-shaped VARCHAR timestamp cast regression, no-reuse matching, Decimal precision, millisecond-boundary and UTC-hour partition tests all passed. Replay/matching jobs were skipped on the push event.
- EXP-0041C status advances from code-defect correction to **CODE VALIDATED / SOURCE PILOT NOT YET RERUN**. Manually dispatch the workflow for 2026-10-07; do not interpret synthetic tests as source-data findings.


## 14. EXP-0041C October 7 pilot — source matching completed (2026-12-17)

- Run [50055809228](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50055809228) succeeded end-to-end. Stage1 replay: 86,400 book records (96 snapshots, 86,304 updates), zero out-of-order timestamps, 86,400 midpoint seconds, 47,807 snapshot-reset deltas excluded, 30,035,438 live-update delta rows. Stage2: 72,065,031 monthly trades scanned, 2,633,238 source-0 Oct7 prints retained, zero invalid timestamps, all 24 UTC-hour partitions complete, 30,035,438 output price-level rows.
- Initial matching diagnostics: gross reductions 1,372,175,396.45134 native units; same-second/same-side/same-price overlap 876,236.3100009758 (0.063857%); ambiguous residual 1,371,299,160.141722; exact-ms overlap 1,288.0499999999993 (0.000093869%). Positive same-second overlap appears in 59,742/172,608 side-second rows (34.6114%). These are descriptive overlaps only, not causal executions or cancellation estimates.
- Important caveats: same-second grouping does not order book and trade events within the second; exact-ms timestamp equality does not prove sequence; source-0 only, RPI excluded; native unit equivalence is not yet independently certified; no replenishment or forward outcome analysis yet.
- Full audit: [EXP-0041C-OCT07-PILOT-AUDIT.md](EXP-0041C-OCT07-PILOT-AUDIT.md).
- **Status:** one-date source pilot completed; liquidity mechanism research remains partial. No participant identity or trading edge promoted.
- Next tasks: verify official order-book/trade size units and contract multiplier; validate absolute-state update semantics on raw samples; add causal timing buckets; segment near-touch versus deep book; build add/reduce/replenishment episodes; test matched controls and forward returns; replicate on selected October regimes before month-wide expansion.


### Quantity-unit audit refinement

- Current OKX API documentation states that derivative order-book level quantity and public trade `sz` are both expressed in contracts; `ctVal` separately specifies contract face value. Therefore raw native counts should be comparable if the October archives preserve the same OKX fields/schema. [Official OKX API guide](https://www.okx.com/docs-v5/en/).
- Still verify archived schema/collector provenance and obtain the historical BTC-USDT-SWAP `ctVal`/multiplier before converting contract counts to BTC or notional. Do not assume the documentation's illustrative 0.01 BTC example is the October historical value.


### EXP-0041C next refinement — event-time depth distance

- Exploratory per-price-level audit on Oct7 found 90.5245% of same-second overlap volume within 1 bp of the final one-second midpoint; same-second overlap/gross-reduction ratio was 1.0743% in 0–1 bp, 0.0693% in 1–2 bp, 0.0218% in 2–5 bp and smaller farther away.
- However 701,381 rows (2.335%) had negative signed distance against the final second midpoint, including 22.16m native gross reductions. This is evidence that second-end midpoint is not an event-time reference for all updates. Treat the near-touch pattern as exploratory only.
- Next code task: persist best bid/ask/midpoint at each individual book update timestamp (or reconstruct event-time midpoint from the replay state); calculate distance using that event-time reference; retain cross-midpoint rows as a separate category; then run causal before/same-ms/after matching and matched-control price-response tests. See the Oct7 pilot audit.


## 15. EXP-0041C — event-time midpoint state capture (2026-12-17)

- Added a compressed per-message state ledger, `book_event_states.csv.gz`, to Stage 1. Each L2 message now records its timestamp, UTC second, action and post-message best bid/ask/midpoint. Snapshot rows are retained in the state ledger for book-state reconstruction; snapshot-reset deltas remain separately labelled and excluded from Stage 2 execution matching. The legacy per-second midpoint file is retained.
- Commit: [0662920](https://github.com/teddyjeremy/btc-okx-market/commit/0662920403d236bca139f230cad376b14932e87b).
- **Not yet source-run validated.** The previous October 7 artifact predates this change. The next manual run must verify exactly 86,400 state rows, monotonic timestamps, valid/crossed/missing midpoint counts, and equality between each second's final valid event midpoint and the legacy midpoint series. Only after those checks should Stage 2 calculate distance from contemporaneous midpoint and distinguish book reductions occurring before, at the same millisecond as, or after aggressive trades.
- Keep the prior final-second midpoint distance bins marked exploratory; no causal execution, cancellation rate, participant identity or trading edge is established.

### Immediate next action

Manually dispatch `.github/workflows/exp0041c-staged-pilot.yml` for `2026-10-07`. After the run, audit the new event-state artifact and extend Stage 2 with event-time distance and timestamp-order buckets before selecting additional October dates.


## 16. Event-sequence join and event-time distance classification

- Stage 1 now writes a unique monotonically increasing `event_seq` on every raw L2 message into both book deltas and post-message book states. This avoids ambiguous timestamp-only joins when multiple messages share a millisecond.
- Stage 2 now attaches the exact post-message midpoint to each live update by `event_seq` and adds price-level reduction totals by absolute distance from that event-time midpoint: 0–1, 1–2, 2–5 and >=5 bps, with a separate valid-midpoint reduction total.
- Commits: [88c5d42](https://github.com/teddyjeremy/btc-okx-market/commit/88c5d42a7f6aab0f043aa4e2b98fddaa95378b3e), [ea4af81](https://github.com/teddyjeremy/btc-okx-market/commit/ea4af81f04ef5f4baa3fd8b94f394a4e76d294b0), [54cbba3](https://github.com/teddyjeremy/btc-okx-market/commit/54cbba353469c6f6a1816fb577a9720f7a46e0e4).
- A test-only failure in run50070120898 was diagnosed: the DuckDB connection had been closed before the appended event-sequence join test. It was moved to the end of the test file. Run50070224639 is queued; no validation success or source replay is claimed yet.
- After validation: dispatch October7 source replay, audit row count/order/midpoint consistency, then inspect contemporaneous distance distribution. Next engineering layer remains causal sequencing against aggressive trades (strictly earlier, same-millisecond ambiguous, strictly later), without reusing trade volume. Same-second overlap and unmatched residual must not be called cancellations.


### Validation correction — distance test expectation

Run50070224639 compiled the pipeline and failed only the synthetic expected-value assertion. For the second test row, price100.01 against midpoint101.00 yields ~98.0198bps absolute distance, not ~0.9901bps. The production SQL output was correct; the test expectation was corrected in [4d15c69](https://github.com/teddyjeremy/btc-okx-market/commit/4d15c6979f1da9d9c1a92a5820dcc4cdd9b75a42). Run50070369455 is queued. Continue only after validation passes; then dispatch the October7 source replay.


**Validation gate passed:** run [50070369455](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50070369455) completed successfully; compile and synthetic tests passed, including same-millisecond distinct sequence joins and contemporaneous distance math. Since it was push-triggered, source replay and matching were skipped. The next step is a manual October7 replay; do not treat this as source-data validation.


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



## 20. EXP-0042 — October opportunity map and composite directional signal (2026-12-17)

New research track added: [EXP-0042](EXP-0042-OCTOBER-OPPORTUNITY-MAP-AND-COMPOSITE-SIGNAL.md).

The research now starts from the actual October price path and asks where long and short entries could have been taken with causal levels, explicit invalidation, reachable MFE/MAE, realistic execution costs and dynamic exits. Build a broad opportunity catalogue before selecting indicator conditions. Candidate location families include prior-session/day extremes, causal swing/range boundaries, causal profile levels, breakouts/retests, failed moves, sweeps/reclaims, trend pullbacks, range rotations and (only after event-time QA) liquidity absorption/replenishment.

The plan defines separate 0–100 long and short evidence scores, initially budgeted across structure/location (20), aggressive flow (20), liquidity behaviour (20), price response/acceptance (15), positioning (10), regime/session (10) and execution feasibility (5). These are model evidence points, **not win probabilities**. Every score must expose component contributions and available-data coverage. Liquidity scoring remains disabled until EXP-0041C source QA and causal matching pass; hourly positioning is unavailable before its October 13 coverage start and must not be imputed. Score thresholds are provisional; calibration to probability requires later chronological out-of-sample outcomes.

October remains discovery (including previously inspected late October); use chronological robustness blocks but do not call them pristine holdouts. Freeze definitions, weights, thresholds, costs and exits before independent November validation. No profitable zone or signal has yet been computed; this is the registered plan, not a result.


## 21. EXP-0042 objective refinement — expectancy and loss control (2026-12-17)

The user clarified that a 50/50 win-loss split is acceptable; the system should not chase a high win rate at the expense of payoff. EXP-0042 now evaluates net expectancy in R, average winner/loser, payoff ratio, profit factor, drawdown, losing streaks, tail loss, MAE/MFE, cost sensitivity and date replication. Entry, structural invalidation, protective stops and dynamic exits must be tested jointly on identical entry cohorts. Fixed-time exits are not the primary strategy. Long/short 0–100 scores remain evidence scores, not win probabilities; score buckets are judged by expectancy and payoff, not win rate alone. See EXP-0042 section 11. No positive edge is claimed yet.

Current workflow status at this update: EXP-0041C run 50083311380 is in progress; validation succeeded and replay is running. Its new source event-state QA has not yet been reported as passed.


## EXP-0042 objective refinement — selective 5R/10R opportunities (2026-12-17)

User clarified that the objective is not frequent trading: identify a small number of unusually strong long/short opportunities, investigate 5R and 10R potential reward-to-initial-risk, and manage losses decisively when the trade thesis is invalidated. A 7-winner/3-loser sample is an aspiration/example, not a guaranteed or forced win rate. The October catalogue must report 2R/3R/5R/10R reachability before invalidation, adverse excursion before target, time-to-target, realistic net costs, dynamic exit capture, opportunity frequency, drawdown and date/regime replication. Do not select setups on gross MFE or score alone; do not increase trade frequency by weakening thresholds. 0–100 scores remain evidence points, not win probabilities. No high-R edge has been demonstrated yet; see EXP-0042 section 12.


## EXP-0042 objective refinement — flexible short-term holding period (2026-12-17)

User clarified that a 7/10 win example is illustrative, not a required win rate. Do not impose any fixed hit-rate target. Evaluate win rate with net expectancy, average winner/loser, payoff ratio, profit factor, drawdown and tail risk. Opportunity frequency is not an objective and no trade quota should be forced.

Holding period must remain short-term: often around 30 minutes to 1–2 hours, sometimes shorter, with flexibility within the previously specified approximate 1-minute to 3-hour envelope. Explicitly exclude 8-hour holds from the primary strategy. Keep 5m as the decision timeframe, 1m/trade data for entry/exit refinement, and 15m/1h/4h for context. Measure how many realistic 2R/3R/5R/10R opportunities are reachable within the intended horizon before invalidation and after costs. Report actual hold-time distributions; do not force fixed 30m/1h exits. See EXP-0042 section 13.


## 4. Latest continuation — EXP-0041C October 7 source QA passed (2026-12-17)

- Run [50083311380](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50083311380) completed successfully: validate, replay and matching jobs all passed.
- Event-state source QA passed for October 7: 86,400 rows; event_seq 1–86,400 with zero gaps/duplicates; zero timestamp-order violations; all 86,400 event midpoints valid; zero mismatch against the final event midpoint per second and the legacy midpoint.
- Replay: 96 snapshots, 86,304 updates, 47,807 snapshot-reset delta rows kept separate, 30,035,438 live-update delta rows; 86,400 valid one-second midpoint states.
- Matching: 72,065,031 monthly trades scanned; 2,633,238 Oct7 source-0 trades; all 24 UTC hours; zero invalid/non-ms timestamps. Gross displayed reductions 1,372,175,396.4513295 native units; same-second same-side same-price overlap 876,236.3100009932 (0.063857%); exact-ms overlap 1,288.05 (0.0000939%). Residual is ambiguous, not cancellation. RPI source1 excluded; native units not converted.
- Audit: `research/strategy-lab/EXP-0041C-OCT07-SOURCE-QA-AND-MATCHING-AUDIT.md`. This is a one-day source QA/matching diagnostic, not a full-October result or trading edge.
- Next: cross-feed causal ordering buckets; replenishment/near-touch/deep liquidity and forward-price response with non-overlapping controls. Then expand to selected October dates after the event-time pipeline is stable.

## 5. EXP-0042 holding-time clarification

Holding periods are not fixed to the illustrative 30m/1h/2h examples. Derive them empirically from October 5m-decision opportunities and causal trade-path replay. 1m/event data refine execution; 15m/1h/4h add context. Report actual holding-time distributions and 2R/3R/5R/10R reachability before invalidation and after costs. The short-term research envelope remains approximately 1m–3h; 8h holds are outside scope. No fixed-duration exit is assumed.


## 8. Continuation update — EXP-0043 implementation

On 2026-12-17, committed the first executable October opportunity-catalogue builder:
- Script: `scripts/build_exp0043_opportunity_catalogue.py`
- Workflow: `.github/workflows/exp0043-opportunity-catalogue.yml`
- Method report: `research/strategy-lab/EXP-0043-OCTOBER-5M-OPPORTUNITY-CATALOGUE.md`

The initial universe includes causal completed-5m 12-bar breakouts/breakdowns, range-edge rejections and range-expansion context. It measures both long and short midpoint paths from the first observed second after the 5m close, with structural-risk proxy and MFE/MAE through 180m. The run is **pending**; do not report event counts, winning zones or an edge until the workflow artifact is inspected. This first pass deliberately excludes unvalidated liquidity/cancellation features and does not yet incorporate profile, session, swing-pivot or derivatives conditioning.


## EXP-0043 first results — 2026-12-17

Workflow 50090643372 completed successfully and produced 2,892 candidate events across all 31 October dates from 8,832 complete 5m bars. Range-edge rejections show the largest favourable excursions: high-rejection shorts (n=539) and low-rejection longs (n=572) had median 30m MFE of 2.96R and 2.87R, with 2R reached at some point in the path by 59.9% and 58.0%. However median initial risk was only ~4bps and median 60m MAE was ~-3.9R for both. This is not a trade win rate or an executable edge. Breakout/breakdown candidates had only 2.2–2.8% 30m 2R MFE reachability under their wide prior-range stop.

No setup is promoted. Next: first-passage barrier ordering, realistic executable bid/ask and cost stress, matched controls with purged overlapping windows, date-clustered inference, and dynamic exits on identical cohorts. See `EXP-0043-OCTOBER-FIRST-RESULTS-AUDIT.md`. Workflow's initial run omitted the intended synthetic tests; the workflow was corrected to run pytest first, pending verification.


## EXP-0044 results — sequential barrier replay (2026-12-17)

The first attempt failed before analysis because the script imported its sibling module as `scripts.build_exp0043_opportunity_catalogue`; this was repaired with a sibling import and documented in `EXP-0044-IMPLEMENTATION-REPAIR.md`. Successful workflow: 50099223400; artifact 17137069170.

The replay processed 2,892 EXP-0043 candidates and emitted 129,924 target/stop/horizon outcomes across 15–180m. At 60m with a 2R target and 2R stop, high-rejection shorts had 48.0% target-first, 45.0% stop-first and 7.1% neither; low-rejection longs had 41.1%, 50.0% and 8.9%. The high-rejection short target-minus-stop incidence difference was only +2.97 percentage points, with a 95% date-cluster bootstrap interval [-4.02%, +10.00%]. Its interval includes zero at all tested horizons. Breakout/breakdown candidates mostly reached neither barrier. These are one-second midpoint outcomes, not executable trade results.

**No strategy is promoted.** High-rejection shorts are the leading follow-up candidate, not a proven edge. Next: executable bid/ask and depth-aware replay, fees/slippage/latency stress, matched controls with purged overlapping windows, and dynamic invalidation/trailing exits on identical cohorts. Keep November untouched for frozen validation. Full findings and limitations: `EXP-0044-FIRST-PASSAGE-REPLAY.md`.


## EXP-0045 — executable rejection replay (preregistered; blocked)

Created `EXP-0045-EXECUTABLE-REJECTION-REPLAY-PREREGISTRATION.md` (commit `a8e228f960e349893f27c700587c2b93f5f08905`). The experiment freezes the EXP-0043 high-rejection short definition and retains low-rejection longs as a comparator. It specifies event-time L2 reconstruction, executable bid/ask entry/exit, depth/partial-fill and quote-age accounting, fee/slippage sensitivity, funding cashflows, dynamic exits without fixed time exits, matched controls, overlap purging and day-cluster inference.

**Status: BLOCKED — no EXP-0045 market replay has run.** EXP-0041C source-ledger QA is complete only for October 7. It does not establish cancellation rates, replenishment episodes or month-wide executable fills. The current connector session has no workflow-dispatch action, so no full-month run was triggered and no execution results are claimed. Required next step: extend the staged L2 event-state pipeline over October (or a predeclared contiguous sample), then replay the frozen EXP-0043 events against actual executable quotes and depth. Keep November frozen. No strategy promotion.


### EXP-0045A — October 7 quote-alignment pilot (corrected; diagnostic only)

The exact join of the EXP-0043 `signal_close_mid` to the final valid EXP-0041C midpoint at the identical `signal_close_sec` matches exactly for all 42 Oct7 events (18 high-rejection shorts; 24 low-rejection longs). All 42 have valid bid/ask states. Median displayed spread was ~0.012 bps; across all Oct7 seconds, p95 was 0.012039 bps, p99 0.012061 bps and maximum 1.208 bps. The earlier reported 1.3–1.7 bps midpoint discrepancy was caused by an invalid alignment calculation and is withdrawn. The same-second alignment does not establish executable fills or total trading cost. Corrected report: `EXP-0045A-OCT07-QUOTE-ALIGNMENT-PILOT.md`.

### EXP-0045B — Oct7 near-touch book-change diagnostic (complete; exploratory only)

Using the 30,035,438 live-update price-level delta rows (snapshot resets excluded), the 42 distinct Oct7 rejection events were inspected in non-overlapping +/-60s windows. Within 0–5 bps of contemporaneous midpoint, the high-rejection short cohort showed pre-event net displayed additions on asks (+130.82 native units/event-second) and net reductions on bids (-103.79); post-event the balance shifted to ask reductions (-11.23) and bid additions (+48.74). The low-rejection long cohort showed no matching pre-event pattern. This is only a one-day descriptive footprint: native units, no matched controls, no causal trade sequencing, no participant identification, and no cancellation/replenishment classification. Full note: `EXP-0045B-OCT07-NEAR-TOUCH-BOOK-DIAGNOSTIC.md`.

**Correction to EXP-0045A:** exact same-second join of `signal_close_sec` to the L2 event-state midpoint matches all 42 events exactly; the earlier reported 1.3–1.7 bps upper-tail discrepancy was an invalid alignment calculation and has been withdrawn. Typical spread was ~0.012 bps, but Oct7 had occasional wide-spread seconds up to 1.208 bps. Corrected report: `EXP-0045A-OCT07-QUOTE-ALIGNMENT-PILOT.md`.


### EXP-0045C — failed-acceptance lead/lag and matched-control design (frozen; not run)

Created `EXP-0045C-FAILED-ACCEPTANCE-LEAD-LAG-AND-CONTROL-DESIGN.md`. This freezes a test of whether pre-signal near-touch depth-normalised ask additions and bid reductions, aggressive trade pressure, quote retreat and candidate replenishment footprints distinguish high-rejection shorts from matched non-event 5m controls. It specifies pre-signal windows, source-0 trade/book timing buckets, no look-ahead matching, overlapping-window purging, date-cluster inference and BH-FDR correction. The Oct7 observation remains hypothesis-generating only. **Not run:** month-wide L2 event-time state and trade-match coverage is still missing; no new empirical edge, cancellation rate, replenishment proof or participant identity is claimed. November remains frozen.


**EXP-0045C design safeguard:** control matching is restricted to covariates measured before the signal bar begins. Signal-bar flow, close location and rejection geometry remain explanatory exposures, not matching variables; otherwise matching could overcontrol the rejection mechanism. This correction was made before any EXP-0045C outcomes were run.

### EXP-0045C engineering continuation — targeted L2 event windows (implementation added; validation pending)

Added `scripts/prepare_exp0045c_event_windows.py` and input-guard tests. Unlike the full-day EXP-0041C source-ledger artifact, this stage reconstructs the complete daily book in exchange-event order but persists only the frozen event/control windows, their raw in-window book states, and reconstructed window-start depth by distance band. Snapshot resets initialise the book and are excluded from live add/reduce rows. The existing staged workflow validation job compiled the new code and passed both the existing trade-matching regression and the new event-window input tests (run 50111137188, success). Its replay/matching jobs were skipped because this was validation only. This reduces unnecessary intermediate storage; it is not yet a trade-matched or executable replay. See `EXP-0045C-TARGETED-WINDOW-EXTRACTOR-ENGINEERING-NOTE.md`.

**Status:** Oct7 extraction and regression against EXP-0041C/0045A/B completed. Next gates: generate pre-signal matched controls; extend across October; scan the monthly source-0 trade archive once for selected windows. Do not infer cancellation, replenishment or participant identity from raw book changes. November remains untouched.


### EXP-0045C — Oct7 targeted-window fixture correction (rerun in progress)

The first targeted-window extraction (workflow 50113164868, artifact 17147180049) completed technically but is invalid for event analysis. Direct comparison with the original EXP-0043 catalogue found only 23/42 exact timestamp/family/direction matches: 18 fixture timestamps were not catalogue events, 18 actual events were omitted, and one overlapping timestamp had the wrong family label. The true October 7 cohort remains 18 high-rejection shorts and 24 low-rejection longs, as recorded in EXP-0045A/B. The first artifact's event-window rows and all derived cohort/book-change summaries are withdrawn.

The fixture was regenerated directly from EXP-0043 and an exact timestamp/family/direction regression test added. Corrected workflow 50119274786 / artifact 17146119991 passed: 42/42 exact catalogue matches, 18 high-rejection shorts and 24 low-rejection longs; 86,400 raw messages replayed; 5,082 state rows and 1,954,730 selected-window update rows emitted. All event-time midpoints match EXP-0043 exactly. Using the same event-second midpoint and strict pre/post phase convention, the corrected independent extraction reproduces all eight EXP-0045B gross near-touch totals to rounding. The earlier run 50113164868 remains invalid and withdrawn. Full reconciliation: `research/strategy-lab/EXP-0045C-OCT07-CORRECTED-EXTRACTION-RECONCILIATION.md`; first-pilot invalidation: `research/strategy-lab/EXP-0045C-OCT07-TARGETED-WINDOW-EXTRACTION-QA.md`. The ask-add/bid-reduce contrast is a one-day descriptive hypothesis only; no matched-control edge, cancellation rate, replenishment proof, participant identity or executable expectancy is established. November remains frozen.


### Next EXP-0045C research gate — matched controls and monthly trade join

The October 7 extraction is now independently reconciled. The most interesting one-day observation is the high-rejection-short pre-event contrast: net displayed adds are +130.82 native units per event-second on the ask and -103.79 on the bid within 0–5 bps, while the low-rejection-long comparator is -20.10 ask / -11.12 bid. This is not a trade signal: repeated churn, repricing, execution and cancellation all remain mixed in these public book deltas. The decisive next question is whether this pattern differs from non-event conditions after matching strictly on information available before the 5m signal bar starts. Use time/session, trailing volatility, prior completed 12-bar range, prior completed 5m flow, spread and pre-window depth only. Do not match on signal-bar flow, close location or rejection geometry. Generate unique controls, report match balance/attrition, purge overlapping outcomes, and date-cluster/BH-FDR the family of tests. Only then extend the same extraction across October and add one-pass source-0 trade timing. November remains frozen.
\n\n### EXP-0045C — pre-signal matched-control pool (complete; outcomes not opened)\n\nWorkflow [50124370194](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50124370194), artifact 17148796742, used the EXP-0014 5m panel and full EXP-0043 catalogue. It matched using only the last completed 5m bar before the signal bar begins: trailing 30m realised volatility, prior 12-bar range width, prior completed 5m flow imbalance, spread, bid/ask top-book depth and bid/ask depth within 5bps. Primary rule: same UTC date and 6-hour UTC session, maximum 2-hour UTC-hour difference, 0.75 global-SD caliper per feature, 1:1 greedy matching without replacement, selected controls non-overlapping, and controls purged from every rejection-event 30m forward window. This produced 97 matched pairs (55 high-rejection shorts, 42 low-rejection longs) across 30 dates; all absolute standardized mean differences are below 0.17. The stricter exact-hour first pass had only 15 pairs. For 180m purge, no controls survive event-window exclusion; do not claim 180m matched-control evidence. No forward outcomes were read. Full audit: `research/strategy-lab/EXP-0045C-PRE-SIGNAL-MATCHED-CONTROL-POOL-AUDIT.md`.\n\n**Next:** extract L2 windows for these 97 event/control pairs across the 30 represented dates, add source-0 trade timing once per monthly archive, validate coverage, and only then open the primary 5m/15m/30m forward outcomes. November remains frozen.\n\n\n### EXP-0045C — matched-window October L2 extraction dispatched\n\nThe 97-pair primary 30m sample is frozen (97 events and 97 controls, 55 high-rejection shorts and 42 low-rejection longs, across 30 dates). Three-shard extraction workflow [50125009312](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50125009312) is running across the corresponding daily 5000-level L2 archives. Each shard reconstructs each full daily book but stores only the matched event/control ±60s windows. A follow-on workflow will scan the October source-0 trade archive once after all three shards succeed. No monthly matched L2, trade-timing or forward-outcome result is claimed yet.\n\nThe corrected Oct7 descriptive result also shows gross book-change churn around 10–16% of starting 0–5bps depth per second on each side, while net change is smaller (high-rejection pre-event ask +0.93% and bid -0.88% of baseline depth per second). This cautions against describing the footprint as a static sell wall or wholesale bid withdrawal; repeated displayed-level churn dominates. See `EXP-0045C-OCT07-CORRECTED-EXTRACTION-RECONCILIATION.md`.\n

### EXP-0045C — October matched L2 + source-0 paired analysis (complete; exploratory only)

The three-shard extraction [50125009312](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50125009312) and one-pass trade/book matcher [50229381180](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50229381180) completed. The matched sample was joined using the frozen pair IDs from control-pool artifact 17148796742: 97 event/control pairs (55 high-rejection shorts, 42 low-rejection longs) over 30 dates. The monthly trade scan covered 72,065,031 raw rows; 409,538 selected source-0 trades were joined, 818 source-1/RPI prints excluded, zero invalid timestamps/selected values; 6,768,639 L2 update rows loaded; all 194 sample IDs present in both book and trade outputs.

The paired report is `EXP-0045C-OCTOBER-MATCHED-L2-FLOW-PAIRED-ANALYSIS.md`. In the primary 5–30s window, event-minus-control directional source-0 imbalance was +0.186 (95% date-cluster CI +0.029 to +0.346; BH q=.160), and gross book churn / starting 0–5bp depth was +1.105 (CI +0.490 to +1.780; q=.054). Neither survives BH q<.05 across 105 metric/window/cohort tests. High-rejection short flow difference was +.224 (q=.172); low-rejection long +.137 (q=.411). One test passed BH: high-rejection short 16–30s average midpoint drift -1.990bps (q=.021), which is an event-conditioned price outcome, not a book-based prediction or executable return. No book-churn or flow feature survived correction.

**Decision:** no strategy promotion, cancellation-rate claim, replenishment proof or participant attribution. The observed pattern is more two-sided displayed turnover and some directional aggressive flow around rejection periods; exact price/millisecond ordering remains unresolved. No executable fills, queue, latency, partial-fill, impact or fee model has been run on this sample. The 180m matched-control design remains infeasible after overlap purge. Next gate: bounded exact-price/exact-ms matching and verified replenishment-candidate analysis, then executable event-time replay with dynamic structural exits and cost sensitivity. October remains discovery; November remains frozen.


### EXP-0045C — bounded exact-price/exact-ms diagnostic (Oct7 pilot)

A bounded raw-feed join was run on the Oct7 event/control samples using exact sample ID, millisecond timestamp, side and price. Across 42 event timestamps plus 42 matched controls (84 sample IDs), 5 of 126,369 book-reduction groups had an exact same-ms/price/side source-0 trade match. The matched overlap quantity was 14.42 native units versus 12,840,058.71 native units of gross reductions (0.000112%). This is too sparse for a cancellation-rate estimate; same-ms cross-feed ordering is still ambiguous without a shared sequence number, and feed timestamp precision/aggregation may also explain sparse equality. Wider ±1s coincidences are not exact and are not causal proof. Full-month exact-price/exact-ms and trade-linked replenishment work remain pending; see the completed book-only restoration pilot in EXP-0045C-PRESIGNAL-DEPTH-RESTORATION-PILOT.md. See Section 10 of the paired-analysis report. No cancellation or participant inference is promoted.


### EXP-0045C — pre-signal same-price depth-restoration pilot (completed; exploratory)

The 97-pair matched sample was extended with a strictly pre-signal restoration diagnostic. Only reductions within 0–1bp and 30–5s before the signal close initiate episodes; the same price/side level is then followed for up to5s, including later updates even if the price moves outside1bp. A restoration is a later update at the same price reaching the pre-reduction quantity; near-touch restoration additionally requires the level to remain within1bp at the recovery update. Subsequent reductions before recovery/5s expiry are collapsed into one episode. The full sample contains80,275 episodes across194 samples.

The reproducible script is `scripts/analyze_exp0045c_presignal_replenishment.py`, tests are `tests/test_exp0045c_presignal_replenishment.py`, and validation workflow `.github/workflows/exp0045c-restoration-validation.yml` passed on run [50235588403](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50235588403) (compile +3 tests). Full report: `EXP-0045C-PRESIGNAL-DEPTH-RESTORATION-PILOT.md`. Across16 side/cohort/definition/horizon tests with date-cluster inference and BH correction, high-rejection short bid-side same-price restoration is lower than controls by2.62pp within1s (95% CI -4.47 to -1.00pp; q=.0176) and5.20pp within5s (CI -8.38 to -2.30pp; q=.0120); bid near-touch restoration differences are -2.76pp (q=.0120) and -4.85pp (q=.0208). Low-rejection long ask-side near-touch restoration at5s is lower by5.97pp (CI -10.07 to -1.65pp; q=.0432); its same-price 5s difference does not pass BH (q=.0705).

Only5/80,275 episodes have exact same-ms/price/side source-0 trade coincidence. These are book-state restoration proxies, not trade-triggered replenishment, cancellation rates, participant attribution or market-maker intent. The near-touch measure can reflect midpoint movement away from a price level. **No strategy promotion:** the signal is conditional on the rejection event and has not been tested for forward returns or executable fills. Next gate: extend to the full EXP-0043 catalogue, then test post-close returns/MFE/MAE and dynamic executable exits. October discovery only; November remains frozen.


### EXP-0045C — restoration feature vs frozen first-passage outcomes (initial check complete)

The 97 event samples were joined 97/97 to EXP-0044 2R/2R first-passage outcomes at30m/60m/120m/180m (388 rows). Post-hoc median splits do not produce a stable filter. For high-rejection shorts, low bid same-price restoration gives target-first share66.7% vs59.3% at60m, but equal59.3% by180m; the near-touch definition does not reproduce the advantage. For low-rejection longs, low ask same-price restoration gives42.1% vs26.3% at60m and42.9% vs25.0% at120m/180m, but the near-touch definition gives only35.0% vs33.3% at60m and38.1% vs30.0% at120m/180m. These small median-split results are unadjusted, selected-sample, midpoint-only outcomes; no execution costs or independent validation. No filter promoted. Full table: `research/strategy-lab/data/EXP-0045C-PRESIGNAL-OUTCOME-CHECK.csv`; join script: `scripts/analyze_exp0045c_restoration_outcomes.py`.

**Next:** extend restoration features to the full EXP-0043 catalogue before another threshold search. Test continuous and preregistered directional refill features against forward MFE/MAE and 2R/2R barriers, with date-cluster inference and multiple-testing correction. Only a stable feature advances to executable replay with dynamic structural exits and full costs. October remains discovery; November frozen.


### EXP-0045C — full 1,111-event rejection-catalogue L2 extraction (in progress)

The source catalogue artifact (workflow50090643372) was validated and frozen to 1,111 rejection events:539 high-rejection shorts and572 low-rejection longs across all31 October dates. Event timestamps are unique and at least300s apart; no ±60s extraction windows overlap. Latest event is Oct31 15:40 UTC. The three-shard 5000-level L2 extraction workflow [50236074608](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50236074608) is running. Each day must pass the full-source QA (86,400 messages,96 snapshots,86,304 updates, zero out-of-order timestamps, zero invalid midpoint window messages). No new restoration or outcome result is claimed until all shards complete and are audited. Preregistration: `EXP-0045C-FULL-REJECTION-CATALOGUE-RESTORATION-PREREGISTRATION.md`.


### EXP-0045C — full-catalogue restoration/outcome analysis code prepared

The analysis script `scripts/analyze_exp0045c_full_rejection_restoration.py` is ready for the full 1,111-event L2 shards. It emits one row per event, retains missing feature coverage, and tests directional same-price/near-touch restoration against EXP-0043 direction-adjusted MFE/MAE at30m/60m/120m/180m and EXP-0044 2R/2R target-first outcomes. Inference is date-cluster bootstrap plus within-date feature permutation, BH across48 tests. It is event-only and cannot establish event-vs-control or executable edge. Regression test: `tests/test_exp0045c_full_rejection_restoration.py`; validation workflow now includes it.


Validation workflow [50236921662](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50236921662) passed compilation and all four restoration-analysis regression tests.


### EXP-0045C full-catalogue analysis — overlap-aware inference refinement

Before interpreting the 1,111-event restoration extension, forward-path overlap was addressed explicitly. Because each event can have 30m–180m outcomes and event timestamps may be only five minutes apart, per-event observations are not independent. The analysis now computes within-date rank associations and gives each UTC date one equal-weight correlation; confidence intervals and p-values resample/sign-flip the daily correlations. First-passage results split barrier resolution from target-first conditional on resolution, retaining the neither rate. The tested family is64 comparisons with BH correction. At most31 daily clusters are available, so this remains October discovery rather than holdout validation. Validation workflow [50237024333](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50237024333) is running. No signal is promoted until the complete L2 extraction and audited outcomes are available.


The post-extraction analysis is automated in `.github/workflows/exp0045c-full-restoration-analysis.yml`; it joins the three L2 shard artifacts with the frozen EXP-0043 and EXP-0044 source artifacts and publishes the complete feature/outcome tables. This workflow is waiting for a successful full-catalogue extraction.



### EXP-0045C — full October rejection-catalogue depth restoration analysis (completed; exploratory only)

The full 1,111-event catalogue was extracted from all31 October 2026 daily 5,000-level L2 archives. Extraction [50238062181](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50238062181) and analysis [50254185496](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50254185496) both completed successfully. Daily source QA passed for all31 dates: 86,400 messages/day (96 snapshots +86,304 updates), zero out-of-order timestamps and zero invalid midpoint messages in selected windows; 2,678,400 raw messages total. The frozen catalogue is539 high-rejection shorts +572 low-rejection longs; event timestamps are unique and separated by at least300s. Directional restoration features exist for538 high-rejection and569 low-rejection events; four events with no eligible depletion episode remain missing.

Full report: `EXP-0045C-FULL-CATALOGUE-RESTORATION-RESULTS.md`. Five-second directional same-price restoration averages28.48% for high-rejection shorts and28.26% for low-rejection longs. Across64 preregistered tests using one equal-weight daily association per UTC date, date-cluster bootstrap/sign-flip inference and BH correction,15 pass q<.05. Strongest coherent result is a positive association between same-price restoration and favourable excursion, alongside lower adverse excursion, in both event families. High-rejection shorts also show greater 30m barrier resolution. **No restoration feature has a corrected association with target-first conditional on barrier resolution.** This points to liquidity/path activity or barrier resolution, not proven directional predictive advantage.

The 2R/2R midpoint target-first shares for high-rejection shorts are44.2/48.0/50.2/50.6% at30/60/120/180m; for low-rejection longs38.6/41.1/44.3/44.9%. These are not executable returns. The full-catalogue study is event-only, not a matched-control experiment; no cancellations, participant identities, institutional actions or market-maker intent are established. No strategy/filter is promoted. October remains discovery and November remains frozen.

**Next:** test whether the restoration feature adds incremental value over a larger strictly pre-signal matched-control sample and other known context; then, only if it survives, replay executable bid/ask fills, depth, latency, partial fills, fee tier, funding and dynamic structural exits. Do not tune a threshold on this same October sample.


## 4. Restoration matched-control work and next gate (reconciled 2026-12-19)

A prior 97-pair matched event/control programme was found and reconciled; it predates EXP-0046. Do not rebuild it or describe it as pending:
- Pre-signal 97-pair pool: workflow 50124370194, artifact 17148796742 (55 high-rejection shorts, 42 low-rejection longs, 30 dates; strict 30m non-overlap).
- Matched L2 extraction: workflow 50125009312, artifacts 17156696596, 17157259324, 17153438347.
- Source-0 trade/book pass: workflow 50229381180, artifact 17195739638.
- Matched restoration pilot: 80,275 eligible depletion episodes across 194 samples. High-rejection short bid-side same-price restoration was lower than controls at 1s (11.83% vs14.03%) and 5s (29.61% vs33.53%), surviving the declared 16-test correction. Low-rejection long ask-side near-touch restoration at 5s was 21.69% vs27.85%, also surviving correction.
- Exact same-millisecond, same-price, same-side source-0 trade coincidence: only5/80,275 episodes. Do not label the broader restoration metric trade-triggered replenishment.
- The 97-event median-split first-passage check was post-hoc and inconclusive; it is not a promotion test.
- Full 1,111-event event-only restoration analysis remains separate: 15/64 corrected associations with MFE/MAE/resolution, none with target-first conditional on resolution. Reproducibility reruns 50259479720 and 50262024115 used identical October inputs.

EXP-0046 was corrected before execution because its original draft proposed rebuilding the already completed 97-pair sample. Its corrected report explicitly marks it superseded before execution.

**Next preregistered work: EXP-0047** — test whether the existing full-catalogue restoration features add information beyond strictly pre-signal volatility, range, flow, spread, depth and event geometry. Use continuous features, date-purged out-of-date folds, date-clustered uncertainty and complete BH correction. Partial hourly OI/positioning remains a separately labelled secondary sample only. EXP-0047 is a plan, not a completed analysis. No strategy is promoted.


### EXP-0047 implementation status — corrected run complete; remaining gates open (2026-12-19)

Corrected run [50464485830](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50464485830) completed every step and uploaded artifact [17300511774](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50464485830/artifacts/17300511774). It emitted32 comparisons from 1,111 joined events; complete prior-panel context coverage88.74%; OOF samples393 high-rejection shorts and452 low-rejection longs;24 contributing dates.

Four BH-significant comparisons are confined to high-rejection-short barrier resolution (same-price and near-touch restoration, 30m/60m). No target-first conditional result survives BH and MFE/MAE error does not improve. The provisional interpretation is incremental prediction of whether either barrier is reached, not which direction wins and not a trade edge.

The audit found the model baseline omitted frozen event-geometry covariates required by the preregistration. The 97-pair sensitivity, context-block ablations, feature/date/family missingness matrix and deterministic hash rerun are also outstanding. EXP-0047 remains open until those gates are completed. See `EXP-0047-FIRST-CORRECTED-RUN-AUDIT.md`. Do not proceed to a strategy promotion or use November yet.
