# Master Research Inventory and Chronological Continuation Roadmap

**Last reconciled:** 2026-12-19 UTC  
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

**Current priority: expand the successful EXP-0041C FIFO temporal-order pilot across the remaining October dates in bounded batches.**

1. EXP-0047 is **COMPLETE — diagnostic / no promotion**. Final workflow [50467778257](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50467778257), artifact [17301103678](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50467778257/artifacts/17301103678), and report [EXP-0047 final diagnostic](EXP-0047-FINAL-DIAGNOSTIC-50467778257.md) record the exact prior-range geometry, full-catalogue model, frozen 97-pair sensitivity, missingness, ablations and deterministic hashes.
2. Full catalogue: three of32 primary tests survive BH, all high-rejection-short barrier-resolution results. No target-first-conditional or MFE/MAE predictive improvement survives.
3. Frozen 97-event matched subset: 24 comparisons emitted under explicitly lower small-sample thresholds; zero survive BH. It does not provide matched-subset support for an incremental directional candidate.
4. Do not run an executable strategy replay on restoration alone. The next measurement task is EXP-0041C multi-date source-0 trade / L2 temporal ordering.
5. The new preregistration [EXP-0041C multi-date FIFO temporal-order diagnostic](EXP-0041C-MULTIDATE-FIFO-TEMPORAL-ORDER-PREREGISTRATION.md) defines strict earlier / same-millisecond-ambiguous / later quantity allocation and event-time distance bands. Workflow [50468286456](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50468286456) completed successfully for October 7, 15 and 27; see [pilot results](EXP-0041C-THREE-DATE-FIFO-PILOT-RESULTS-50468286456.md). All three dates passed event-state QA. Strict trade-before-book allocation was only 0.0010–0.0021% of gross reductions, while 99.936–99.945% remained unmatched under the strict same-second/exact-price/side FIFO convention. This is not a cancellation estimate or causal order attribution.

**Other major open workstreams:** expand exact price-level/source-0 trade matching from the three-date pilot to the remaining October dates; finish the player-proxy transition matrix and time-of-day/regime studies; complete the original Q1.3–Q1.6 price-formation questions; and develop/replay only a small number of long/short candidates with structural invalidation and dynamic exits. No validated strategy exists. October remains discovery only; November remains sealed.

Historical Batch 0/EXP-0041C notes below are retained as an audit trail. The October 7 and multi-date source-data pilots were subsequently completed; do not repeat the old "no price-level matching result exists" status. The month-wide exact price-level study remains unfinished.

 
## EXP-0041C pilot completion — 2026-12-19

The three-date FIFO temporal-order pilot (October 7, 15 and 27) completed in [workflow 50468286456](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50468286456), artifact [17305732687](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50468286456/artifacts/17305732687). The job passed compilation, synthetic no-reuse/FIFO regressions, source replay, exact-decimal summary generation and artifact upload. Each date reported 86,400 event-state rows and zero sequence-gap/duplicate, timestamp-order or midpoint mismatch counts.

The strict FIFO trade-before-book share of gross reductions was 0.001027% (Oct7), 0.002112% (Oct15) and 0.001285% (Oct27). The unmatched reduction residual was 99.936–99.945%. Same-second overlap was 0.055–0.064%, demonstrating why same-second matching must not be described as a same-event execution match. The unmatched residual is not a cancellation estimate; the FIFO method is not matching-engine reconstruction or causal attribution. See [EXP-0041C pilot report](EXP-0041C-THREE-DATE-FIFO-PILOT-RESULTS-50468286456.md).

**Next gate:** run the frozen pipeline on remaining October dates in bounded batches, retain per-date QA and missingness, then publish a month-wide per-date panel with hour and event-time distance breakdowns. Do not pool blindly or count pilot dates twice. No market-maker, institutional, cancellation, spoofing or directional edge claim is justified by this pilot. October remains discovery-only; November remains sealed.

 
## EXP-0041C remaining-October expansion — batch 1 queued (2026-12-19)

The multi-date workflow was generalized so the exact-decimal summary validates against the supplied date list rather than assuming exactly three rows. Its first expansion batch is October 1–3 UTC. Workflow [50479428657](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50479428657) was created by the workflow-file commit and is currently pending behind the earlier queued run in the same non-cancelling concurrency group. Do not count a batch as complete until all dates have per-date stage metadata, matching metadata, event-state QA, summary rows and uploaded artifacts.

A documentation/preregistration push also created run [50478707278](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50478707278) from the earlier workflow revision; it is a redundant re-run of the original three pilot dates, not new October coverage. Preserve its run record but do not treat it as an additional sample. The October 1–3 batch is the first new coverage batch.

The current workflow still emits event-time distance bands but not a complete hour-of-day reduction panel. Hourly stratification remains a separate analysis gate and must be added before interpreting intraday patterns. Continue in small batches, reconcile per-date results, and never infer cancellation or participant intent from unmatched residuals.


## EXP-0041C October 1–3 expansion COMPLETE (2026-12-19)

Corrected workflow [50481346030](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50481346030) completed successfully for exactly October 1, 2 and 3 UTC. Artifact [17312419541](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50481346030/artifacts/17312419541), 1,048,320,176 bytes; ZIP SHA-256 `b888a276a18228580f7f5bb3d910e26918e6ae7a1928e1f5f5a1d890e9a7963c`. All three dates passed compile, synthetic FIFO/no-reuse regression, source replay, exact-decimal summary and upload. Each date had 86,400 event-state rows and zero sequence-gap/duplicate, timestamp-order or midpoint-mismatch QA counts.

Strict trade-before-book allocation was 0.001095% (Oct1), 0.001710% (Oct2), and 0.001231% (Oct3) of gross reductions. Same-second overlap was 0.0266–0.0747%; exact-ms overlap 0.000051–0.000093%; unmatched reduction residual 99.925–99.973%. The unmatched residual is not a cancellation estimate. Results agree directionally with the Oct7/15/27 calibration pilot: strict earlier trade matching is tiny relative to gross displayed reductions. No cancellation, spoofing, market-maker identity, order-owner intent or directional edge is inferred.

Full report: [EXP-0041C October 1–3 expansion results](EXP-0041C-OCTOBER-01-03-EXPANSION-RESULTS-50481346030.md).

**Next action:** process October 4–6 with the same frozen pipeline. After bounded date batches, reconcile month-wide coverage and add the missing hour-of-day reduction panel before intraday interpretation. Keep pilot dates distinct and avoid double-counting. October remains discovery-only; November remains sealed.
