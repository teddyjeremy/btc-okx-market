# EXP-0024 — Participant-behaviour event catalogue and dynamic exit research

## Research objective

Move the strategy programme away from treating conventional indicators as independent entry filters. The objective is to infer observable participant behaviour from the sequence of trades, price response, liquidity, positioning, volume profile and derivatives data, then identify a small number of repeatable situations in which one side is vulnerable.

The long-term research target is a shortlist of up to ten high-conviction trade archetypes with large realised reward relative to risk. Ten is a target for discovery, not a quota: do not manufacture setups or describe any setup as certain. A setup is retained only if it has repeated, chronological, cost-aware evidence.

Indicators remain useful as measurements of what market participants may be watching or reacting to. They are not automatically entry conditions. Each indicator must be located in the event sequence and interpreted in context.

## Core questions

For each event, reconstruct:

1. What was the market context before the event (1m execution state; completed 5m decision state; completed 15m, 1h and 4h context)?
2. Where was price relative to prior highs/lows, VWAP, volume-profile POC/VAH/VAL, round-number areas and visible liquidity?
3. Which side initiated trades, how concentrated were prints by size, and how much price progress did that aggression achieve?
4. Did displayed opposing liquidity hold, replenish, withdraw or get consumed? How did the book change before and after the event?
5. Did open interest, funding, mark/index premium and public account/top-trader positioning support or contradict the price/flow interpretation? Preserve coverage and publication lags.
6. What happened immediately after the event? Did price continue, stall, reverse, sweep and reclaim, or accelerate?
7. Which participants appear vulnerable under the observed evidence? State this as an inference, never as known identity or private intent.
8. What observable event invalidates the trade thesis? What liquidity or structure offers a plausible profit objective?

## Event families to operationalise

These are event labels to measure, not pre-approved strategies:

- Aggressive buying absorbed at resistance / aggressive selling absorbed at support.
- Aggressive flow exhaustion: increasing effort with declining price progress.
- Liquidity withdrawal / vacuum followed by directional repricing.
- Liquidity replenishment and repeated defence of a price area.
- Sweep of a prior high/low followed by reclaim or failed reclaim.
- Breakout acceptance versus breakout failure and trapped late entrants.
- Breakdown acceptance versus breakdown failure and trapped late sellers.
- Trend pullback continuation versus pullback failure.
- Price/OI divergence and potential position build-up or unwind.
- Crowded-account versus top-trader-position divergence.
- Volume-profile acceptance, rejection, POC migration, VAH/VAL reclaim and low-volume-node traversal.
- Volatility compression followed by expansion, distinguishing genuine initiative from stop-driven displacement.

Every event definition must be deterministic, timestamp-safe and documented before outcome analysis. Keep long and short interpretations separate.

## Data and timing rules

- Instrument: OKX BTC-USDT-SWAP; October 2026 dataset unless a later, genuinely new period is added.
- Primary decision timeframe: completed 5m bar.
- Execution and event evolution: 1m and available 1s book/trade observations.
- Context: completed 15m, 1h and 4h bars, joined backward as-of only.
- No future information in event labels, thresholds, profile calculations, positioning joins or exit decisions.
- Trade prints used for a decision at close time t must have timestamps strictly less than t.
- Preserve normal public trades and RPI separately; do not assume RPI is displayed-book liquidity.
- OI/positioning/funding retain documented availability lags and coverage; no forward filling.
- Historical liquidation prints and exact participant identities are not available in the current dataset. Liquidation/stop zones remain proxies.
- Native contract quantities must not be labelled BTC or USD until contract-size conversion is independently verified.
- October 21–31 has already been inspected in previous experiments; it is not a pristine holdout.

## Entry research

Do not add an indicator because it improves a broad correlation. For each event family, compare:

- Event alone.
- Event plus location/context (profile, prior extremes, VWAP, liquidity).
- Event plus participant response (aggressor flow, price impact, replenishment/withdrawal).
- Event plus derivatives/positioning context where coverage permits.
- Event plus multi-timeframe context.

The purpose of ablations is to establish which evidence changes the interpretation and improves decision quality. Report how many independent UTC dates and distinct events support every result. Avoid counting overlapping horizons as independent trades.

A setup must have a precise observable trigger, a next-available executable entry reference, a thesis, an invalidation condition and a profit objective. Do not optimise a large Cartesian product of indicator thresholds.

## Dynamic stop-loss research

A fixed time exit is not the strategy. Time-based exits may be retained as diagnostic benchmarks or as a hard maximum holding-time safety limit (intended strategy horizon approximately 1 minute to 3 hours), but not as the primary exit logic.

Test causal, event-aware protection rules:

1. **Structural invalidation:** stop beyond the price level whose acceptance would disprove the event thesis (for example, a failed-reclaim level or defended absorption zone).
2. **Volatility-aware buffer:** scale the structural buffer to volatility observed at that moment; do not use future range.
3. **Behavioural invalidation:** exit when the opposing side begins producing sustained price progress, the original absorption/defence disappears, or the expected price impact changes sign.
4. **Liquidity-state invalidation:** exit if the liquidity that supported the thesis withdraws or the opposing side's depth/replenishment changes materially.
5. **Profit protection:** once the market has moved favourably, test trailing structural levels and giveback limits that respond to realised volatility and current market structure.

Stops must be evaluated on the full observed path. If stop and target could both have been touched inside the same coarse bar and sequence is unknown, use a conservative adverse ordering or mark the trade ambiguous; never assume the favourable fill.

## Dynamic take-profit research

Test exits based on the reason the trade was entered:

- Next opposing liquidity pool or prior swing extreme.
- Volume-profile POC / VAH / VAL and high-/low-volume areas.
- Liquidity-node traversal, including whether price accepts beyond the node or rejects it.
- Deterioration in directional price progress per unit of aggressive flow.
- Reappearance of opposing absorption or replenishment.
- Opposing flow/positioning shift that contradicts the original thesis.
- Partial profit at a first objective, with a runner only while the original thesis remains valid.
- Adaptive trailing exit that captures continuation but gives back less when the move stalls.

Compare full exit, staged exit and runner variants. Profit targets must be knowable from information available at entry or updated causally during the trade.

## Replay and evaluation

- Replay non-overlapping trades, one open position per configuration, using next-available execution observations.
- Use actual bid/ask book-walk VWAP where a valid reconstructed book exists; otherwise clearly label the execution proxy.
- Include verified exchange fees when contract/account fee tier is known; until then show 0/1/2 bps-per-side sensitivities.
- Include funding cashflows only after settlement direction, timing and contract semantics are validated.
- Stress latency, book age, partial fills and depth consumption; do not treat static displayed depth as guaranteed fills.
- Report expectancy, average win/loss, win rate, profit factor, median and tail outcomes, maximum adverse/favourable excursion, giveback, holding time, daily concentration, drawdown and bootstrap intervals.
- Optimise on development dates only; freeze definitions and thresholds before the later chronological segment. Since October's later segment has already been inspected, it is a diagnostic replication, not untouched validation.
- Collect genuinely new dates before calling any setup validated.

## Candidate selection standard

The aim is high reward relative to risk, not high win rate at any cost. Rank candidates by robust net payoff ratio, net expectancy, downside tail, drawdown, consistency across independent dates and sensitivity to execution costs. A high average produced by one outlier is not a reliable edge.

A setup may enter the shortlist only when:
- its behavioural explanation is coherent and supported by observable measurements;
- its event definition and entry are reproducible;
- its dynamic invalidation and profit-taking rules are causal;
- net outcomes survive realistic execution and cost stress;
- results are not dominated by one or two dates or a small number of outliers;
- the effect is stable under reasonable parameter perturbations;
- chronological new-date validation is positive.

No setup is guaranteed. The final shortlist may contain fewer than ten.

## Immediate dependencies

1. Correct and validate EXP-0022's date-local event-ID join before interpreting any depth execution result.
2. Completed EXP-0023A/B: all 72,065,031 trades represented; 8,800 causal profile rows validated, with source separation, additive quantity reconciliation, 70% value-area checks and explicit incomplete-window invalidation. See [EXP-0025A findings](EXP-0025A-volume-profile-behavioural-event-interactions-49741439781.md).
3. Completed first profile/event join in EXP-0025A: all 3,500 EXP-0024A episodes matched to profiles. No profile-conditioned entry filter replicated; 1h POC is retained only as a candidate first profit reference for prior-low sweep/reclaim events.
4. Next: replay the prior-low sweep/reclaim events against the one-second bid/ask path. Compare structural stops below the sweep low with entry-time volatility buffers, behavioural reclaim-loss exits, 1h POC/VAH objectives, and a causal trailing stop activated only after favourable movement. The 180m horizon is a safety cap, not the exit signal.
5. Record every rejected as well as retained event family in the experiment register.

## Explicit non-goals

- No blind indicator stacking or threshold mining.
- No claim to know the identity, private stop, liquidation price or intention of an institution.
- No fixed 30/60/180-minute exit presented as the final strategy.
- No promotion based on the previously inspected October later segment.
- No forced target of exactly ten strategies if the evidence supports fewer.


## Deterministic event definitions for the first catalogue

The first catalogue must be generated independently of the old Candidate A entries. Create one row per event occurrence, with a stable event ID, event family, direction, level reference, trigger close, event severity, pre-event context, and later path outcomes. Keep all non-events as the comparison population.

### A. Sweep and reclaim of prior extremes

At completed 5m close t, calculate prior rolling high/low from bars strictly before the current bar (separately 4h, 24h and prior UTC session). A bullish sweep/reclaim candidate occurs when the current 5m low trades below a prior low and the current close finishes back above that same prior low. A bearish version is the mirror image at a prior high. Record penetration distance, close-back-inside distance, wick/body proportions, approach speed, volume/flow and volatility. The trigger is the completed reclaim close, not the earlier intrabar penetration. Do not assume the exact order of high/low inside a 5m candle.

### B. Failed breakout / failed breakdown

A bearish failed-breakout trigger occurs when a completed bar first closes above a previously known resistance reference, then a later completed bar closes back below that reference. A bullish failed-breakdown is the mirror image. Record time outside the level, maximum excursion, number of closes accepted beyond it, volume/flow during the excursion and reclaim, and whether open interest changed. The trigger is the reclaim close; entry must use the next available executable observation. Do not label the first breakout bar a failure using future information.

### C. Acceptance and rejection at volume-profile value

Use only causal source-0 normal-trade profiles from EXP-0023 as the primary view, with RPI and all-source sensitivity separate. Define approach, close-through, reclaim, repeated retest and acceptance as separate events. For each POC/VAH/VAL, retain signed distance, profile age/coverage, POC migration, value-area width, local node distance and trade delta. A profile level is a traded-volume reference, not proof of institutional orders or a stop pool.

### D. Aggressive-flow effort versus price result

For each direction and 1m/5m window, calculate aggressive quantity, signed flow imbalance, price change in the pressure direction, realised range, and progress per unit of aggressive quantity. Normalize effort and progress using trailing, strictly historical distributions. An absorption candidate is unusually high opposing aggressor effort with unusually low price progress, plus evidence that opposing displayed liquidity persists or replenishes. Exhaustion is a sequence in which effort remains high or increases while incremental price progress falls. Test buy and sell pressure separately. A single large imbalance is not sufficient.

### E. Liquidity withdrawal and replenishment

Measure changes in near-touch depth and price-level persistence around event windows, separating best-level, top-5/top-10 and wider depth. Distinguish a book becoming thinner because it is consumed from a book becoming thinner because displayed orders are withdrawn. Use trade matching only as a same-price/time proxy; do not call the residual exact cancellations or queue replenishment. Record book age, update gaps, spread and visible-depth coverage. A static wall is not automatically defended liquidity.

### F. Price / open-interest / positioning divergence

Classify price-up/OI-up, price-up/OI-down, price-down/OI-up and price-down/OI-down states over causal 1h/4h/24h changes. Keep contract-count and notional units separate. Account ratios and top-trader ratios are public cohort aggregates, not identities or verified institutional PnL. Test whether a state changes the interpretation of an independently detected event; do not use it to create an event after seeing the outcome.

### Event episode de-duplication

Events of the same family, direction and reference level that occur within the same uninterrupted episode must not be counted as independent trades. Merge repeated triggers until price has left the level zone or a predeclared reset condition occurs. Report raw trigger count and de-duplicated episode count. For cross-family overlap, retain a common episode key so the same market move is not counted several times as independent evidence.

### Outcome path fields

For every event, compute from the next executable observation onward: best favourable excursion, worst adverse excursion, time-to-first-touch of candidate structural invalidation and profit objectives, time-to-1R/2R/3R, maximum giveback after each MFE milestone, and the first observable behavioural invalidation. Keep mid-price path diagnostics separate from executable bid/ask or book-walk fills. If stop and target ordering is ambiguous at the sampling resolution, use conservative stop-first treatment or mark the event ambiguous.


## Implementation dependency correction (15 December 2026)

The first EXP-0024 workflow failed before analysis because it required the EXP-0023 profile artifact, which did not exist after the original four-hour profile job timed out. EXP-0024 is intended to be an independent behavioural event catalogue, so this dependency was removed.

The catalogue now starts from the validated EXP-0014 full-market five-minute panel. It can therefore investigate prior-extreme sweeps/reclaims, failed breakouts, aggressive effort versus price progress, and top-of-book depth withdrawal/replenishment without waiting for volume-profile calculations. Profile cross/reclaim events are conditional: they are added when the causal profile columns are present in the input.

Two additional descriptive state families are included when their source fields are available:
- Price/OI quadrants using completed one-hour price return and one-hour OI contract-count change. Both long and short forward outcomes are recorded for each state so the data, not a preselected directional story, determines whether either side has an advantage.
- Aggregate positioning divergence between the all-account long/short account ratio and top-trader long/short position ratio. Both trade directions are measured; these public aggregates do not identify institutions or individual traders.

The independent workflow now downloads the EXP-0014 panel rather than the failed EXP-0023 artifact. It completed successfully in [run 49595663044](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49595663044), producing 22,931 raw triggers and 3,500 same-family episodes. The first findings are recorded in [EXP-0024A findings](EXP-0024A-first-behavioural-event-catalogue-findings-49595663044.md). No setup is promoted. The only candidate carried to path reconstruction is the prior-low sweep/reclaim long; its 60m mean was positive in both October segments but tails were severe, prior-session-low strength was concentrated on October 26, and 180m outcomes reversed in the later segment. The prior-high short did not reproduce. The first run had no profile event families because profile columns were not present in the independent input. Dynamic stop/target research remains a separate next stage: fixed-horizon forward outcomes are diagnostics, not a trading strategy or time-based exit rule.


## EXP-0025A completed profile interaction update (16 December 2026)

The causal trade-print profile panel is complete and validated in [EXP-0023B run 49595331571](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49595331571). The profile/event join and interaction analysis completed in [EXP-0025A run 49741439781](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49741439781). All 3,500 event episodes joined with zero unmatched timestamps. Normal/RPI/combined quantities reconcile; 70% value areas pass integrity checks.

For prior-low sweep/reclaim long episodes, the 1h POC above the trigger close was reached by the 60m 5m-MFE path in 64.6% of development cases and 59.1% of the previously inspected later cases (median distance 14.51/11.76bps). 1h VAH was reached in about 49% in both. These are target-reach diagnostics, not executable fills or target-before-stop proof.

Profile quartiles and normal-vs-RPI delta divergence did not provide stable entry filters. Example: the normal-selling/RPI-buying 1h delta state averaged +11.78bps in development (n31) but -17.07bps later (n17). Do not promote this divergence.

The next stage is a one-second event replay with the frozen sweep/reclaim event set. Test event-low structural invalidation with a volatility buffer, loss-of-reclaim behavioural invalidation, 1h POC/VAH objectives and a causal trailing stop. Use observed ask for long entry and bid for exit; one position per configuration; fee sensitivity and path-gap audit. Fixed 60m/180m exits are comparison and safety-cap diagnostics only.


## EXP-0025B completed dynamic-exit replay decision (16 December 2026)

The corrected one-second replay is complete in [run 49742033250](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49742033250); findings are in [EXP-0025B](EXP-0025B-sweep-reclaim-dynamic-exit-replay-49742033250.md).

The prior-low sweep/reclaim set contained 187 reference labels but only 176 unique completed-5m trigger timestamps. Simultaneous 4h/session/24h reference labels were merged into one market episode, preferring the broadest reference, to prevent counting the same candle as multiple trades. The replay produced 854 configuration-trade rows across seven predeclared exit families. All completed trades entered one second after the signal and had complete sampled one-second paths with maximum observed gap of one second.

Every tested exit family had negative mean net results in both October segments after observed spread crossing plus 2bps round-trip stress, before exchange fees. The three-second loss-of-reclaim exit triggered on 50/73 development trades and 32/40 later trades. For the 0.25 ATR stop / 1h POC objective, the POC was reached before the structural stop in only 29/68 development and 17/39 later trades. The +1R / 0.5R trailing stop did not rescue the setup. No exit is promoted.

**Interpretation:** the immediate next-second entry after a 5m close-back-above reference is not a valid rule. The event frequently fails to establish sustained acceptance. The next experiment should focus on the sequence *after* the reclaim and test entry timing, not search more stop multipliers or profile filters.

## Next experiment: EXP-0025C post-reclaim acceptance and retest entry

Use the same frozen 176-episode cohort and one-second path. Compare only a small, predeclared set:
1. Immediate entry baseline (already measured in EXP-0025B).
2. Sustained acceptance: require a fixed, predeclared run of consecutive one-second bids above the reclaimed reference before entering; set a maximum wait and record events that never qualify.
3. Retest-and-hold: require price to revisit a narrow zone above the reclaimed reference, avoid acceptance below it, then recover above a predeclared confirmation threshold before entry.

For each entry rule, record entry distance from the reference, delay, risk to the sweep-low invalidation, missed events, subsequent retest failures, and target distance to the entry-time 1h POC/VAH. Reuse the same structural invalidation and target logic from EXP-0025B so entry timing is the only changing dimension. Replay one position at a time, preserve the 180m safety cap, report path gaps and the same cost sensitivities. Freeze thresholds before evaluating results; do not optimize a wide grid. If neither acceptance nor retest improves net expectancy and downside tails, reject the event family rather than keep tuning it.


## EXP-0025C completed entry-timing decision (16 December 2026)

[Run 49742798653](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49742798653) compared immediate entry, 30-second sustained acceptance and retest/bounce entry on the same frozen prior-low sweep/reclaim episodes, holding the 0.50 ATR structural stop and 1h POC target constant. Findings: [EXP-0025C report](EXP-0025C-post-reclaim-entry-timing-49742798653.md).

Neither confirmation rule created a stable edge. Development/later mean net outcomes after observed spread plus 2bps round-trip stress were:
- Immediate: -3.88 / -1.85bps.
- 30-second acceptance: -2.60 / -4.17bps.
- Retest/bounce: -1.66 / -8.45bps.

The retest rule generated only 22 development and 12 later trades; 75 episodes were invalidated below the reclaim before entry and 49 never completed the required retest/bounce. Acceptance increased entry distance and initial risk; it did not reproduce. No variant had PF>1 in both segments.

**Final decision on this event family:** reject the prior-low sweep/reclaim as a standalone strategy under the tested definitions. Do not tune additional seconds, retest widths, or ATR multipliers on October.

## Next experiment: EXP-0026A full-market aggressive-flow absorption catalogue

Move away from candle-only sweep labels and study the participant interaction more directly using the full one-second trade/book series:
- Aggregate one-second trade flow and visible 10-level depth into completed one-minute bars; retain signed buy/sell contracts and normal/RPI separation where available.
- Detect high aggressive sell effort with unusually weak downside price progress, alongside persistent or increasing displayed bid depth and positive bid-side imbalance. Mirror the definition for aggressive buying at resistance.
- Require a subsequent one-minute confirmation of opposing initiative (price progress through the prior minute extreme plus signed flow turning in the opposing direction). The event trigger is the confirmation close, not the earlier setup bar.
- Use trailing historical quantiles only, shifted so the current observation cannot set its own threshold. Report setup count, confirmation rate, independent UTC dates and same-direction episode deduplication.
- Measure 1/5/15/30/60/180m path outcomes as discovery diagnostics, then replay only surviving event types using next-available one-second ask/bid and structural invalidation at the defended setup extreme.
- Keep the full-market non-event population as a comparison group. Do not call the event institutional absorption, cancellation, liquidation or stop hunting; those identities are not observable.
- Keep long and short event families separate. No entry/exit rule is promoted until non-overlapping replay, realistic costs, tail-risk analysis and genuinely new-date validation.


## EXP-0026A/B completed absorption catalogue and control decision (16 December 2026)

The source-separated full-market absorption catalogue completed in [run 49743653093](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49743653093). It used normal public trade prints as the primary effort measure, RPI separately as context, and one-second displayed 10-level depth aggregated to one-minute observations. It found 733 sell-absorption setups and 730 buy-absorption setups; the next-minute confirmation conditions occurred 184 and 218 times before episode deduplication.

The long-side sell-absorption confirmation had positive mean 30m and 60m outcomes in both October segments, while the short mirror was negative at 60m in both. The long 60m development median was still negative (-2.76bps) and the 10th percentile was -49.85bps. The event study is overlapping and not executable.

The stricter setup-versus-confirmation control completed in [run 49744179703](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49744179703). Same-direction setup episodes were deduplicated before cohort assignment. Long confirmed episodes: 60 development / 27 later; unconfirmed setup controls: 178 / 84. At 60m, confirmed mean net was +6.62/+10.63bps versus +0.24/+5.55bps for controls. The paired daily difference was +3.94bps development with a wide 95% interval [-17.28,+25.01], and +11.15bps later [0.13,+25.01] across only ten previously inspected dates. The development interval includes zero. The short mirror remains negative.

**Decision:** carry only the confirmed long sell-absorption cohort to a one-second execution audit. This is a research candidate, not a strategy. The next replay must include the unconfirmed setup controls and preserve the strict setup-first deduplication used in EXP-0026B.

## Next experiment: EXP-0026C one-second execution and dynamic exit replay

For the strictly deduplicated long confirmed and unconfirmed setup cohorts:
- Entry at the first one-second ask after the next-minute confirmation/control close.
- Structural invalidation below the low of the five-minute setup window, buffered by a predeclared fraction of that setup-window range.
- Compare the entry-time normal-trade 1h POC and 1h VAH as profit objectives.
- Compare a causal trailing stop that activates only after +1R and follows the high-water bid with a fixed fraction of initial risk; never loosen the structural stop.
- One position at a time per cohort and configuration; use observed one-second bid/ask proxy, report every skipped event, and preserve the same cost sensitivity (+2bps round-trip stress and 0/1/2bps per-side fees).
- Audit path gaps, entry delay, initial risk, target-before-stop ordering, MFE/MAE, giveback, day concentration and daily bootstrap intervals.
- 180 minutes remains a maximum safety cap only. The exit must be structural/behavioural, not a timer.
- Do not carry the short absorption mirror forward unless new data changes the evidence. No setup is promoted without genuinely new dates.


## EXP-0026C completed one-second replay decision (16 December 2026)

The confirmed long sell-absorption cohort and unconfirmed setup controls were replayed in [run 49744608967](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49744608967). Entry was the first one-second ask after the next completed one-minute close. Stops were below the five-minute setup low with a buffer based on the setup-window range; targets were the entry-time normal-trade 1h POC/VAH; the alternative trail activated after +1R and followed high-water bid by 0.50R.

The profile-target configurations were negative in development. The trailing configuration averaged +1.98/+2.58bps confirmed in development/later before exchange fees, but fell to -0.02/+0.58bps at 1bp per side and -2.02/-1.42bps at 2bps per side. Profit factor was only 1.11/1.18 before fees, average win/loss below 1, and 10th-percentile outcomes -62.83/-50.30bps. Paired daily confirmed-minus-control intervals included zero. The paths had complete sampled one-second coverage, but this does not guarantee queue fills.

**Decision:** do not promote or further tune the absorption setup on October data. It does not meet the high reward-to-risk standard.

## Next independent event family: EXP-0027 liquidity contraction and vacuum

Investigate sudden near-touch depth contraction as a distinct event, with the central question: does price become more sensitive to aggressive flow when opposing displayed liquidity disappears?

Predeclare:
- Near-touch bid/ask depth contraction at top 1, top 5 and top 10 levels, separately.
- Distinguish contraction accompanied by aggressive executed volume (possible consumption) from contraction without comparable executed volume (possible withdrawal, not proven cancellation).
- Normalize contraction and flow using trailing historical distributions only.
- Measure immediate and delayed price impact at 1s/5s/30s/1m/5m, long and short separately.
- Record spread, book age, update gaps, depth replenishment and whether the move continues or reverses after liquidity returns.
- Compare contraction events with matched same-hour/volatility non-event observations.
- Use the full one-second book and trade data; preserve normal/RPI separation where source-specific flow is available.
- Do not label the event as institutional cancellation, stop hunting or liquidation. It is a visible-depth state and response study.
- If a contraction event survives the discovery screen, replay it with next-available bid/ask, structural invalidation and adaptive profit protection. No fixed-time exit as the strategy.
