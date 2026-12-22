# Master Research Inventory and Chronological Continuation Roadmap

**Last reconciled:** 2026-12-20 UTC  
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

## 10. Current next action — PRIORITY RESET (2026-12-19)

**Stop expanding EXP-0041C for now.** The October 1–3 expansion passed its engineering gate, but this narrow matching exercise is not the main research objective and must not consume the next work cycle. October 4–6 is not a priority batch. Do not run more FIFO date batches unless a concrete market-behaviour question requires that measurement.

### The work now moves to opportunity discovery

The next research cycle must answer: **which observable participant-behaviour sequences create the most repeatable long or short opportunity on the 5-minute decision chart?** Do not start with another broad feature screen. Use the already-built October 5m panel, 1m path, event catalogue, profile/reference features, trade flow, order-book context and available derivatives data.

Run one joined transition study with these pre-specified families:

1. **Crowd breakout chase → failure → opposite-side response.** At prior-day/week highs/lows, range edges, round numbers and causal profile references, measure breakout attempts, acceptance/rejection, late aggressive flow, opposing depth, and subsequent opposite-side flow/price response.
2. **Aggressive initiative → absorption/weak progress → reversal or continuation.** Separate the initial initiative from the post-event path; measure whether opposing depth holds, replenishment-consistent response appears, and whether flow flips or price accepts beyond the level.
3. **Liquidity thinning/depletion → price acceleration or failed move.** Use only observed book state and event timing; do not label unmatched reductions as cancellations or infer a market maker.
4. **Crowded leveraged positioning → stress/relief.** Use hourly OI and account/top-trader ratios only from their actual partial coverage start (Oct13 onward), with daily series separately labelled. Treat liquidations as unobserved; test only observable stress proxies.
5. **Indicator-following crowd reaction.** Use RSI/Stochastic, MACD/MA, Bollinger/Donchian, VWAP, ATR, OBV/CVD and profile/reference levels as candidate watched references. The question is whether price/flow behaviour around those references changes—not whether an indicator predicts returns in isolation.

### Required output of this cycle

- One event ledger with mutually exclusive event definitions, UTC timestamps, direction, regime, data-coverage flags and forward paths.
- Matched controls sampled from the same day/time/regime with disjoint event/control windows.
- For each family: event count, control count, target-first/stop-first/neither, MFE/MAE, post-event flow flip/persistence, depth state, OI/positioning availability, and results by 5m/15m/1h context.
- Report both gross midpoint outcomes and executable next-bid/ask replay with realistic costs. Do not call MFE reach rates win rates.
- Show strongest positive findings and strongest counterexamples. Correct for multiple testing and cluster uncertainty by UTC date.
- End with a ranked shortlist of at most three candidate mechanisms, or explicitly conclude that none merits a strategy replay.

### Decision gates

1. No more pipeline/infrastructure experiments unless a specific required input is missing or invalid.
2. No more univariate indicator screens.
3. Do not rerun rejected families unchanged (including prior sweep/reclaim, absorption-only and static-depth variants).
4. Do not expand FIFO matching merely to complete the calendar. Revisit only if transition results show a specific event where exact trade/book ordering can change the conclusion.
5. Only promote a candidate after a complete non-overlapping 5m trade replay with structural invalidation, dynamic stop/trailing and dynamic target management, fees, spread, slippage and delay.
6. October is discovery only; November remains sealed for frozen-rule validation. Hourly OI/positioning analysis must start only where actual coverage exists.

**Immediate next task:** build and run the joined transition study using existing validated artifacts. The first deliverable is a behavioural findings report, not another data pipeline.



### EXP-0048 — October 7 L2 transition pilot audit (2026-12-19)

The October 7 corrected L2 event-window artifact was inspected for the 42 frozen rejection events (18 high-rejection shorts, 24 low-rejection longs). The next-60-second median signed midpoint response was adverse for both groups (-0.95bps and -0.74bps respectively); event-level gross book changes were asymmetric but not interpretable as cancellations, inventory or participant identity. No matched controls or source-0 flow join were present, so this is a narrow diagnostic and not an edge. See [EXP-0048 report](EXP-0048-OCT07-L2-TRANSITION-PILOT.md).

**Month-wide transition study remains the priority.** The required Q3 liquidity-enriched artifact is run 49487211487 (2.20GB). A direct connector download failed; resolve source access through the GitHub Actions runner or another existing artifact handoff. Do not substitute the one-day pilot for the month-wide study, and do not start another FIFO calendar expansion.


### EXP-0049 result and next gate (2026-12-19)

EXP-0049 completed in [run 50501939918](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50501939918). It joined the existing Q3 one-second book panel with independently rebuilt source-0 October aggressive flow and the frozen EXP-0043 event catalogue. The run produced 2,011 events across four families and 282 controls attached to 172 events (8.55% event coverage).

Initial first-passage results do not show a robust rule: high-rejection shorts reached target first 49.1% and stop first 50.0%; low-rejection longs 48.5% and 51.1%. Range breakout/breakdown events reached neither 1R midpoint barrier in about 63–66% of observations. Median approximate net terminal returns after half-spread plus assumed fee/slippage were negative for all four families (-3.30 to -6.69 bps). This is not an executable replay or win-rate claim.

Audit found the matching code did not implement the volatility-quintile condition described in its comment; only 172/2,011 events received controls; there is no date-cluster bootstrap or multiple-testing correction; event overlap remains; and extremely small initial-risk values make normalized R excursions unstable. The paired-control subset is exploratory and not representative. OI/positioning was not joined. No family is promoted.

**Next:** EXP-0050 should correct measurement and control design for these same four mechanisms: tick-aware risk floor, raw-bps plus R reporting, actual volatility-regime matching, match-coverage audit, disjoint/overlap handling, UTC-day block uncertainty and a small preregistered comparison set. Then test whether post-event flow persistence/flip, reference acceptance and depth response add information beyond the event label. Add OI/positioning only from its true October 13 coverage onward with lag. Do not expand to more indicator screens or return to calendar FIFO expansion.


### EXP-0050 implementation and execution gate (2026-12-19)

EXP-0050 is preregistered in [EXP-0050-PREREGISTRATION.md](EXP-0050-PREREGISTRATION.md). Code `scripts/analyze_exp0050_transition.py` and workflow `.github/workflows/exp0050-transition-study.yml` are committed. Workflow [50504155379](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50504155379) is queued.

This corrects EXP-0049's sparse/non-volatility-matched controls and unstable near-zero R denominators. It uses a chronological 60m de-overlap, same-date/direction/date-specific completed-5m volatility quintile controls, ±120m matching, event-free control windows, a risk floor based on max(original risk, 2bps, two ticks, two spreads), raw bps and R outputs, UTC-day cluster bootstrap and BH adjustment. It reuses the EXP-0049 source-0 flow artifact and Q3 panel rather than reprocessing raw trades. No OI/positioning join in this pass. Wait for output and inspect coverage and QA before interpreting any result; do not relax matching constraints post hoc.


### EXP-0050 control-feasibility correction (2026-12-19)

The first implementation's control exclusion (±60m around every original event across all families) was recognized as likely to eliminate almost all candidate controls given the catalogue's event density. Before interpreting any outcomes, the preregistration and script were revised: retain one event per family per three-hour interval; require control forward windows to contain no original same-family event and not overlap a retained same-family event window; separate selected controls by 60m within family. Cross-family windows remain separate and are handled by UTC-day clustering. The revised script commit is queued behind the initial run under the same workflow concurrency group. Treat any failure of the first revision as a design-feasibility issue only, not a market finding.


EXP-0050 engineering note: the first execution [50504155379](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50504155379) stopped before outcome analysis because the first implementation's exact 5m wall-clock grid and reversed volatility-window timestamp guard yielded zero valid control candidates. The guards were corrected to use nearest observed seconds within two seconds. Intermediate queued/running versions were cancelled before analysis; the latest corrected run is [50504593488](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50504593488). This is a measurement/eligibility bug, not evidence for or against any market hypothesis.


### EXP-0050 corrected matched transition result and EXP-0051 gate (2026-12-19)

EXP-0050 completed successfully in [run 50504593488](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50504593488), artifact [17315708986](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50504593488/artifacts/17315708986). It reduced 2,011 original events to 620 de-overlapped observations; 471/620 (75.97%) received 858 same-day, same-direction, same-volatility-quintile controls. Applied risk uses max(original, 2bps, two ticks, two spreads); inference uses UTC-day cluster bootstrap and BH across four predeclared family comparisons.

Key result: high-rejection shorts underperformed controls by -9.61bps (95% day-cluster CI [-17.09,-2.04], q=.0115); low-rejection longs by -16.96bps ([-26.58,-7.96], q<.001). Retire those broad labels as direct entries. Breakdown shorts outperformed controls relatively by +16.41bps ([+8.77,+24.91], q<.001); breakout longs by +12.36bps ([+3.45,+22.05], q=.008). However, their own mean cost-stressed 60m outcomes remained -0.88bps and -6.53bps respectively; median outcomes were -8.32 and -7.73bps, and only 21.6% / 17.0% reached the 1R target first while 56–60% reached neither barrier. Thus relative advantage is not a positive-expectancy trade rule. No strategy promoted. Full report: [EXP-0050 results](EXP-0050-CORRECTED-MATCHED-TRANSITION-RESULTS.md).

**Immediate next study EXP-0051:** limit work to the two remaining mechanisms (breakout/breakdown). Test whether post-break reference acceptance, source-0 flow persistence/flip and opposing 10-level depth response jointly distinguish better from worse outcomes beyond the event label. Predeclare a small feature set, preserve raw bps, use disjoint forward windows and day-cluster inference. Do not reopen rejection entries or broad indicator scans. Add OI/positioning only via a separate October 13+ coverage-aware lagged join. October remains discovery; November sealed.


### EXP-0050 sequence slice and EXP-0051 hypothesis gate (2026-12-19)

A post-hoc, hypothesis-generating slice of 237 matched breakout/breakdown pairs examined 30s reference acceptance × directional source-0 flow persistence. It is explicitly **not preregistered**. The strongest cell was breakdown + reference still accepted at 30s + same-direction sell flow persisted (n=63): event-minus-control net60 +20.23bps, UTC-day cluster CI [+9.38,+31.93], BH q<.001. Its event mean net60 was +4.91bps but the day-cluster interval spanned zero; only 22.2% reached 1R target first and 63.5% reached neither barrier. It is a candidate mechanism, not a trade edge. Breakout paired differences were positive in both flow states but q=.067 after eight-cell correction; this does not isolate persistence as a breakout discriminator. Opposing-depth thinning did not separate the groups clearly. See the exploratory section in the [EXP-0050 report](EXP-0050-CORRECTED-MATCHED-TRANSITION-RESULTS.md) and reproducible slice script `scripts/analyze_exp0051_sequence_slice.py`.

**Next:** freeze the breakdown acceptance + persistent sell-flow hypothesis in an EXP-0051 preregistration before any further parameter search. Require a clean sample audit, disjoint event/control windows, date-cluster inference and raw-bps path reporting. Then test structural invalidation and executable next-bid/ask dynamic exits only if the event-level result is positive and first-passage ordering is improved. Do not call this an institutional footprint or strategy edge. October remains discovery; November remains sealed.


### EXP-0051 preregistered: delayed-entry breakdown sequence (2026-12-19)

Preregistration: [EXP-0051](EXP-0051-PREREGISTRATION.md). This corrects a critical timing issue in the post-hoc sequence slice: reference acceptance and persistent flow are only known at +30s, so a tradable test must enter after confirmation and measure all returns from that decision time. Frozen candidate: 12-bar breakdown short remains below broken reference at +30s and source-0 sell flow persists over the first 30s. Use post-confirmation bid entry / ask exits (or explicitly labelled midpoint+spread quote approximation), 1bp/side fee and slippage plus fixed cost sensitivities, structural invalidation on reference reclaim, +3R target and a 1R trailing giveback activated after +1R. Three hours is censoring only, not a forced time exit. No strategy candidate proceeds unless standalone post-entry net expectancy is positive with day-cluster uncertainty, not merely better than controls. Not yet executed; no result claimed.



### EXP-0051 final result and research gate (2026-12-19)

EXP-0051 completed in [run 50508556186](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50508556186), artifact [17317759005](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50508556186/artifacts/17317759005). The +30s breakdown acceptance + persistent source-0 sell-flow confirmation retained 81/154 de-overlapped signals across 30 dates. However, the output's +1.07bps primary mean incorrectly included one still-open 3h-censored path as a realized trade. Correctly excluding it leaves 80 closed trades with mean -0.31bps at 1bp/side slippage, median -3.01bps and day-cluster 95% interval [-4.17,+4.23]bps. Closed-trade cost sensitivity means at 0/1/2bps per-side slippage are +1.69/-0.31/-2.31bps; all intervals include zero.

The matched-control comparison did not execute: a control-exclusion bug removed all nearby controls because the candidate's own event was inside the ±3h exclusion, while the matching window was ±120m. Thus no paired result exists. This is an implementation defect, not evidence for or against relative performance. Since the standalone preregistered gate fails after correct censor handling, **close this exact delayed-entry breakdown family; do not tune or promote it**. Full audit: [EXP-0051 final report](EXP-0051-DELAYED-ENTRY-FINAL-AUDIT.md).

**Research direction:** stop repeating variants of the same breakdown acceptance/flow-persistence rule. Return to the broader evidence map and choose a genuinely different, predeclared mechanism using October only; keep November sealed. Any next candidate must define executable entry and exits before looking at its outcomes, explicitly separate censored paths from realized trades, prove control feasibility on timestamps before replay, and pass standalone net expectancy with day-cluster uncertainty before further development.


### EXP-0052 completed: no edge; close the hypothesis (2026-12-19)

Corrected run [50513527131](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50513527131) passed every workflow step and uploaded artifact [17319753665](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50513527131/artifacts/17319753665). A timestamp-unit bug was fixed: raw trade buckets are milliseconds and the Q3 panel uses seconds. The corrected run joined all 8,832/8,832 trade bars. It produced 996 events, but only 23/495 high-concentration events (4.65%) found eligible controls (25 control rows). All eight preregistered paired comparisons had day-cluster confidence intervals crossing zero and BH q-values >=0.263. Full-catalogue approximate 60m net means were -2.59bps long and -3.57bps short under half-spread plus assumed 1bp/side fee and slippage. This is not a fill simulation. **Decision: no edge; close this exact hypothesis and do not tune thresholds/matching.** See [EXP-0052 final report](EXP-0052-LARGE-PRINT-CONCENTRATION-RESULTS-50513527131.md). Keep October as discovery and November sealed.

**Next research direction:** choose a genuinely distinct mechanism, not another threshold variant of large-print concentration. Require pre-run feasibility checks for event/control counts, causal joins, cost assumptions and artifact QA; then preregister before viewing outcomes. No strategy is validated and no live bot is authorised.


### EXP-0041C batch 2 — October 4–6 completed (2026-12-19)

Workflow [50514549805](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50514549805) completed successfully. Compilation, synthetic FIFO/no-reuse regressions, all three daily replays, exact-decimal summary generation and artifact upload passed. Artifact [17323330882](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50514549805/artifacts/17323330882) contains 85 files; ZIP size 906,788,074 bytes; SHA-256 61556472fa1d3883671a7b88bc1ef099cb890530ee0a99fb5d4e37107123d825.

Per-date event-state QA: all three dates contain 86,400 rows; sequence gap/duplicate count = 0; timestamp out-of-order count = 0; event-vs-legacy midpoint mismatches = 0; valid event midpoints = 86,400/86,400.

| UTC date | Book update rows | Source-0 trade rows | Same-second overlap / gross reductions | Exact-ms overlap / gross reductions | Strict trade-before-book / gross reductions | Book-before-trade / gross reductions | Same-ms ambiguous / gross reductions | Unmatched reduction residual |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Oct 4 | 17,129,658 | 1,091,818 | 0.035870% | 0.000068% | 0.000712% | 0.035089% | 0.000068% | 99.964131% |
| Oct 5 | 30,927,994 | 2,534,997 | 0.059512% | 0.000111% | 0.001757% | 0.057665% | 0.000090% | 99.940488% |
| Oct 6 | 25,941,556 | 1,879,014 | 0.055994% | 0.000052% | 0.001391% | 0.054556% | 0.000047% | 99.944006% |

Strict timestamp-ordered source-0 trade-before-book allocation is extremely small (0.0007–0.0018% of gross reductions), while broader same-second overlap is much larger. Same-second overlap must not be treated as executed quantity. The approximately 99.94–99.96% unmatched reduction residual is ambiguous and is not a cancellation estimate. FIFO is a quantity-allocation convention, not matching-engine reconstruction or proof of causality; source-1 RPI remains excluded and quantities remain native units.

Decision: batch 2 passes engineering and source-QA gates; no participant identity, cancellation, hidden-order or trading mechanism is inferred. Keep dates separate. Next bounded batch is Oct 8–10 (Oct 7 is already a pilot/calibration date); no method changes.


## EXP-0053 completed and closed — indicator signal-transition behaviour

Corrected workflow [50623357085](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50623357085) completed successfully using the existing EXP-0020 indicator panel artifact 16876401106. It processed all 8,800 October 5m panel rows and produced 3,466 de-duplicated transitions and 25,442 event/control outcome rows across 14 frozen RSI, Stochastic, MACD and Bollinger transition families.

The apparent strongest development-period result was RSI(14) crossing down through 30 followed by a long outcome: 40 events at 180m, mean +25.24bps, median +24.13bps and 70% positive. It failed to carry into the previously inspected Oct 21–31 slice: 25 events, mean -15.33bps, median -4.71bps and 48% positive. Stochastic oversold-cross and Bollinger lower-break long results also weakened/reversed in the later slice. MACD bullish-cross long outcomes were negative in both slices at 30m and 60m. Positive paired event-control differences frequently coexisted with negative standalone event returns.

**Critical post-run audit:** control forward windows were not required to be disjoint from event windows or one another; control timestamps were not retained; controls may be reused; and the bootstrap interval weights daily means while the displayed paired difference is event-weighted. Therefore low BH q-values cannot establish a causal crowd response. The EXP-0020 outcome is a cost-stressed proxy, not order-level execution. No participant identity or indicator usage is observed.

**Decision: close EXP-0053 as diagnostic only. No strategy candidate promoted; no threshold/period variants or rerun.** Full report and audit: [EXP-0053 results](EXP-0053-INDICATOR-SIGNAL-RESULTS-50623357085.md). Updated preregistration: [EXP-0053](EXP-0053-PREREGISTRATION.md). Artifact: [17364961685](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50623357085/artifacts/17364961685).

**Next:** move away from another univariate indicator screen. Select a distinct mechanism from the existing validated trade/book/flow artifacts, with a concrete participant-footprint hypothesis and a pre-run timestamp/control feasibility audit. Keep October as discovery and November sealed. Do not restart infrastructure or FIFO calendar expansion absent a demonstrated data blocker.


## EXP-0054 running — mark/index basis × aggressive flow (2026-12-20)

A distinct participant-footprint question is now frozen: when the OKX perpetual mark/index premium becomes unusually positive or negative, does contemporaneous aggregate aggressive flow help distinguish basis continuation from normalisation/reversal? This is not an institution-identification claim. The study reuses the existing EXP-0020 panel artifact [16876401106](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49532636873/artifacts/16876401106), whose EXP-0014 source already contains the 1m mark/index premium joined to completed 5m bars with a 60-second lag. No raw archive rebuild is required.

Four mutually exclusive event classes are preregistered: positive/negative basis z-score extremes (±1.5, prior-only 288-bar reference, minimum 96 observations) crossed with buyer-/seller-initiated aggregate flow. Events are globally de-overlapped by 180m. Up to two controls are matched within the same UTC date and 6h block using lagged volatility, return, spread, depth, ATR, prior basis z-score and prior flow ratio. Crucially, each control's full 180m forward window must be disjoint from every event/control window; timestamps are retained. Both long/short stressed outcomes at 15/30/60m, equal-day bootstrap and BH correction are reported. Oct21–31 is previously inspected; November remains sealed.

Workflow [50627623886](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50627623886) was triggered by commit `877df28d82aba19ffe30a5bf3ff1e151993a38e0`; status was pending at last check. Preregistration: [EXP-0054](EXP-0054-PREREGISTRATION.md). Script: `scripts/analyze_exp0054_basis_flow.py`. No results or edge are claimed until output coverage, control-window disjointness and results are audited.


### EXP-0054 closed — basis deviation × aggressive flow (2026-12-20)

Corrected run [50638021562](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50638021562), artifact [17371270622](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50638021562/artifacts/17371270622), passed all workflow steps using the existing EXP-0020 panel. Basis coverage was 8,800/8,800 rows, but strict 180m global event de-overlap yielded 141 events and only 9 matched events (6.38%) with 12 unique control timestamps. The 32 family × side × horizon × split cells had typically one or two events; day-cluster intervals, bootstrap p-values and BH q-values were null. The four families are based on rolling basis z-score sign (relative deviation), not absolute raw premium sign. The first implementation is superseded: it used 60m rather than 180m spacing and permitted overlap between two controls for one event. The corrected implementation reserves each selected 180m control window immediately and disallows overlap. **Decision: inconclusive; no edge; close without relaxing thresholds or matching.** Full audit: [EXP-0054 report](EXP-0054-BASIS-FLOW-RESULTS-50638021562.md). Do not treat the previously inspected Oct21–31 slice as independent validation; November remains sealed.

**Next gate:** do not start another parameter variation of basis × flow. Choose a distinct market mechanism from existing validated artifacts, and run a timestamp-only event/control feasibility audit before any outcome analysis. No strategy is validated and no live bot is authorised.


### EXP-0055 feasibility audit queued — UTC-hour liquidity and aggressive-flow impact (2026-12-20)

A distinct session/microstructure question is queued: does UTC hour change displayed top-10 liquidity conditions and the price impact of comparable aggregate aggressive flow? This is not an institution-identification claim. The first pass is deliberately feasibility-only: inspect repeated-day support, timestamp gaps and non-null coverage for signed flow, total flow, spread, bid/ask top-10 depth, realised volatility, prior return and ATR. It must not inspect forward outcomes or rank hours. Existing input is EXP-0020 artifact 16876401106; no raw data rebuild. Script `scripts/audit_exp0055_hourly_feasibility.py`; workflow `.github/workflows/exp0055-hourly-feasibility.yml`; preregistration `EXP-0055-PREREGISTRATION.md`. Proceed to outcome analysis only after the timestamp/coverage audit passes and a separate outcome design is frozen. October discovery only; November sealed.


### EXP-0055 completed — UTC-hour liquidity and aggressive-flow impact — no promotion (2026-12-20)

Corrected run [50642262606](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50642262606) succeeded end-to-end; artifact [17372507656](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50642262606/artifacts/17372507656). Primary Oct1–20 model: 5,400 complete rows / 20 dates; Oct21–31 diagnostic: 2,887 rows / 11 dates. Three of 24 hourly flow slopes were nominally p<.05 (00, 02 and 12 UTC), but none survived BH correction (minimum q=0.2089); model R²=0.0159. No hour-specific flow-impact edge or trading filter promoted. Descriptively, median aggressive flow and 12-bar realised volatility peaked at 14 UTC; both were elevated 13–16 UTC, while top-10 median depth was lowest at 21 UTC. These are activity/liquidity descriptions, not player identities or executable opportunity claims. Full report: [EXP-0055 final results](EXP-0055-HOURLY-LIQUIDITY-RESULTS-50642262606.md).


### EXP-0056 — displayed-liquidity wall interaction — Stage 1 passed; near-touch event feasibility next (2026-12-20)

Corrected all-50-level audit [50655859454](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50655859454), artifact [17380060447](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50655859454/artifacts/17380060447), completed successfully. All 31 daily archives / 218,720,933 raw rows were processed. Median maximum ladder reach was 0.9970bps bid / 1.0069bps ask; no second had any level reach 10bps; median ordering inversions were zero. The 5–10bp q95 values are sparse conditional observations, not continuous coverage. Stage 2 is scoped to 0–1bp and 1–2bp primary bands, with 2–5bp secondary sensitivity; 5–10bp excluded from primary inference. Stage 2 first reports past-only event counts, independent-date support, persistence and data coverage only; no forward outcomes until event definitions and matched-control/non-overlap design are frozen. Full results: [EXP-0056 feasibility report](EXP-0056-WALL-FEASIBILITY-RESULTS-50655859454.md). Oct21–31 remains diagnostic only; November sealed.


### EXP-0056 Stage 2 complete — provisional wall-event catalogue; outcome gate closed (2026-12-20)

Corrected run [50663585634](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50663585634), artifact [17382726159](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50663585634/artifacts/17382726159), passed all steps. The valid-top-quote filter excludes seconds with non-positive best bid or crossed/locked ask; Stage 1 found 22 such seconds. Corrected catalogue: 31,002 threshold-crossing rows (bid/ask 0–1 bps: 11,202 / 11,316; bid/ask 1–2 bps: 4,022 / 4,462); 2–5 bps: zero. Events occur on 30–31 dates per supported band. Corrected membership/price/size matches the preliminary catalogue, while q99/history values change on 104/111 rows respectively. Oct1–20: 19,105 rows; Oct21–31 diagnostic: 11,897.

**Important:** this is not yet the final preregistered sample. The script currently uses past-only q99 crossings but has not applied the preregistered minimum size relative to local band depth. Repeated exact-price appearances also mean catalogue rows are not independent episodes. No forward outcomes were read. Next: add event-time band depth/size ratio, freeze its use and deterministic same-price episode grouping, then freeze matched-control and global non-overlap design before opening any outcomes. Full report: [EXP-0056 Stage 2 results](EXP-0056-WALL-EVENT-CATALOGUE-RESULTS-50663585634.md). November remains sealed.


## EXP-0057 — complete 5m candidate trade replay — ONE LONG CANDIDATE ONLY (2026-12-20)

Corrected workflow [50668357933](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50668357933) completed successfully; artifact [17382339085](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50668357933#artifacts). The first attempt [50668240203](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50668240203) failed due duplicate seconds in the joined execution panel; corrected replay reconstructs one quote per UTC second from raw `book_seconds`, latest `exchTimeMs`, and passed QA with 2,678,352 observations. Four frozen-threshold regime/momentum candidates produced 1,272 signals.

**Only candidate retained:** long deep-pullback in a completed 1h downtrend / middle-volatility regime, with completed 5m six-bar momentum at/below development q20 (−13.5765bps). Next observed second entry; stop 1.5× previous-six-bar mean range; target 2R; 60m maximum hold. With observed spread crossing plus an additional 1bps round-trip cost, development Oct1–20 (33 trades) returned +3.84bps/trade, 54.55% wins, PF1.30; Oct21–31 previously-inspected diagnostic (39 trades) +5.90bps/trade, 51.28% wins, PF1.52. At +2bps extra cost, mean remained +2.84/+4.90bps. Sequence drawdown was 111.26/166.50bps. This is a candidate only: small sample, selection bias, Oct21–31 not pristine OOS, actual OKX fees/funding/queue/partial fills/impact not included. No short candidate held a meaningful edge in the diagnostic slice. The result does not prove the trapped-side/forced-exit hypothesis.

Full report: [EXP-0057 replay results](EXP-0057-5M-CANDIDATE-TRADE-REPLAY-RESULTS-50668357933.md). **Next:** freeze this one candidate, add actual OKX fee/funding and execution stress, then validate unchanged on a fully QA'd untouched period. Do not tune on November. Strategy status remains V0.0; no live deployment.


### EXP-0058 complete — Candidate A trade-ledger/mechanism audit (2026-12-20)

Enriched-ledger replay [50670217581](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50670217581) passed every step; artifact [17383808089](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50670217581#artifacts). The artifact now includes a CSV and Parquet trade ledger with entry-time momentum, flow, top-5 depth, spread, 1m context, 1h regime and UTC hour. For the frozen A long (1.5× six-bar mean-range stop, 2R target, 60m max hold, spread crossing +1bps extra RT stress), executed non-overlapping trades were n=33 development and n=39 previously-inspected diagnostic. Means +3.84/+5.90bps, but day-cluster 95% CIs include zero (−0.55 to +10.34; −0.68 to +13.88bps). Exit counts development target/stop/time 6/13/14; diagnostic 11/15/13. Signal-event paths show a typical 60m bounce (median MFE +30.96/+26.80bps) alongside adverse excursion (median MAE −16.70/−20.90bps); these are event-level paths, not executed trade returns. Entry feature medians overlap between winners and losers; no stable filter is supported. **Decision: Candidate A remains exploratory only.** It may reflect a generic short-term rebound; short covering, liquidation exhaustion, passive absorption and participant identity are not established. Next is a matched non-signal control test under same regime/momentum/hour/spread/volatility/flow-depth conditions and disjoint forward windows. Full report: [EXP-0058](EXP-0058-CANDIDATE-A-TRADE-MECHANISM-AUDIT-50670217581.md).


## EXP-0059B — Candidate A matched-control audit (2026-12-20)

Corrected-design run [50673200095](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50673200095), artifact [17384563594](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50673200095#artifacts), completed successfully with 17 globally disjoint candidate/control pairs across 14 UTC dates. The raw ledger contained all 102 expected outcome rows. An audit found the summary pivot had incorrectly included UTC hour as a key, splitting candidate/control pairs when they occurred in different hours of the same six-hour block. Its doubled pair counts and blank paired differences/CIs are invalid.

The raw ledger was independently re-pivoted using pair ID, date and horizon. Candidate A minus control mean close differences were −13.98bps at 15m, −11.73bps at 30m and −17.60bps at 60m; all three date-cluster 95% intervals include zero. Candidate A mean MFE was lower than controls at all three horizons. At 60m, candidate MAE was −40.48bps versus −20.58bps for controls; paired difference −19.90bps, unadjusted date-cluster interval [−35.56, −4.44]bps. Only this one of nine descriptive intervals excludes zero, so interpret cautiously. Full calculation and limitations: [EXP-0059B audit](EXP-0059B-CANDIDATE-A-MATCHED-CONTROL-AUDIT.md).

The pivot was fixed in commit `eb43a8dfc7ce26ac3cbb73a8de3ed65757666122`; reproduction run [50673975031](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50673975031) was triggered to regenerate the canonical summary. Until it passes, the independently recomputed raw-ledger figures above are the valid calculations; the original artifact summary is not.

**Decision:** Candidate A did not outperform near-threshold matched controls in this small sample. Its average close outcomes were negative and weaker than controls; adverse excursion was worse. No Candidate A promotion, no parameter tuning, and no bot rule. The initial replay's positive average does not establish incremental value. Next: pursue a distinct preregistered mechanism or later genuinely untouched, QA'd data; do not run another Candidate A threshold variation.


## EXP-0056 Stage 3 — local wall concentration and episode catalogue (2026-12-20)

Following the Stage 2 gate, a past-only event-catalogue refinement is running; no forward outcomes are loaded. The frozen event filter now requires the largest single-level quantity at a side/distance band to be at least 10% of the total displayed quantity in that same band (levels 1–50). Same exact-price appearances in the same side-band separated by no more than 60 seconds are grouped into one episode. The preregistration addendum freezes these definitions before outcomes: [EXP-0056 preregistration](EXP-0056-DISPLAYED-LIQUIDITY-WALL-PREREGISTRATION.md).

Script: `scripts/audit_exp0056_wall_events.py`; workflow [50674558693](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50674558693) was triggered on the first implementation commit, and corrected-head workflow [50674570711](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50674570711) was triggered after fixing the band-depth projection. The corrected-head run is pending at last check; the first run is still processing. Only a fully successful corrected-head run and artifact audit can establish event/episode counts. No forward price outcomes have been inspected. Next gate: review event support and date coverage; only then freeze the matched lifecycle outcome design.


## EXP-0056 Stage 3 complete — local wall concentration and episode catalogue (2026-12-20)

Corrected workflow [50674570711](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50674570711) completed all steps; artifact [17387570364](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50674570711/artifacts/17387570364). The first implementation run [50674558693] failed due to a missing `band_depth` projection and is superseded. Canonical report: [EXP-0056 Stage 3 results](EXP-0056-STAGE3-WALL-EPISODE-RESULTS-50674570711.md).

Frozen event definition: past-only trailing one-hour q99 (minimum 1,800 historical observations), largest single-level quantity at least 10% of total displayed quantity in the same side/distance band, and same exact-price/side-band appearances grouped when no more than 60 seconds apart. It yielded 31,002 candidate appearances / 27,623 episodes across all 31 days. Development Oct1–20: 19,105 / 16,877; diagnostic Oct21–31: 11,897 / 10,746. Bid/ask 0–1bp appearances 11,202 / 11,316; bid/ask 1–2bp 4,022 / 4,462; 2–5bp zero. Only 8.31% of episodes had multiple appearances; median and p90 count were one. This is event support only; no forward outcomes were inspected and no edge is inferred.

**Next:** perform the actual wall lifecycle outcome study—approach, touch, rejection versus traversal—against matched non-wall levels, with same-date/time-block, prior volatility, spread, distance, band-depth and lagged aggressor-flow matching; enforce global non-overlap of every event/control forward window, date-cluster inference and BH correction. Do not loosen frozen event definitions if sample support falls. October 21–31 remains diagnostic, November sealed. No bot rule or strategy promoted.


## EXP-0056 Stage 4 design frozen (2026-12-21; implementation pending)

The Stage 3 episode timestamps were audited without reading forward prices. A chronological greedy pass across all side-bands retains at most 689 episode starts with globally disjoint 60-minute windows (20–23 per date; mean 22.2). This is only an upper-bound overlap-feasibility result, not a matched sample or power claim. Stage 4 outcome definitions and controls are now frozen in the EXP-0056 preregistration: exact-price touch, first 1bp rejection-versus-traversal barrier within 60m, explicit ambiguous/not-visible states, 5/15/30/60m midpoint path outcomes, matched ordinary non-q99 levels, and global non-overlap across event/control windows. The outcome implementation and matching audit are still pending; no forward outcomes or strategy result are claimed. Do not relax the frozen design if support is low.


## EXP-0056 Stage 4E corrected inference — complete; no promotion (2026-12-22)

Corrected run [50900801501](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50900801501) passed using the frozen Stage 4D artifact and corrected null-centred two-sided date-cluster bootstrap. Sample: 250 matched pairs / 500 paths; 20,000 bootstrap replicates; 56 tests per period with BH correction. Survivors: development 7/56, diagnostic 0/56, all October 10/56. Development discoveries cluster in ask-side 0–1bp traversal/15m path and ask-side 1–2bp return/MFE outcomes. Diagnostic ask 0–1bp traversal remains directionally positive (+18.18pp) but q=.2406; no diagnostic metric survives BH. The pooled October findings are not independent validation. Earlier Stage 4E p/q runs are superseded due to the bootstrap-tail bug.

**Decision:** no strategy promoted. This is a discovery lead only; midpoint paths omit execution/fills/costs and book-level disappearance is not proof of cancellation. See [corrected Stage 4E report](EXP-0056-STAGE4E-INFERENCE-RESULTS-50900801501.md) and [updated preregistration](EXP-0056-DISPLAYED-LIQUIDITY-WALL-PREREGISTRATION.md). Do not retune using the diagnostic dates. Next meaningful gate is a single frozen ask-side mechanism tested with realistic quote-side execution on genuinely untouched data; absent that data, leave the result non-promoted rather than manufacture another October variant.
