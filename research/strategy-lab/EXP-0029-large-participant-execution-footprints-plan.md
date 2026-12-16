# EXP-0029 — Large-Participant Execution, Position-Building and Liquidity-Seeking Footprints

## Purpose

Investigate how market makers, institutional execution desks, large directional traders, arbitrageurs and other participants may build, hedge, distribute or unwind BTC-USDT-SWAP exposure while limiting visible price impact. The objective is to recognise observable evidence of positioning and execution before a directional move becomes obvious, then test whether any resulting behaviour creates a repeatable opportunity.

This is not an attempt to claim we can read private intentions. Public aggregate market data cannot identify a trader, reveal an order's purpose, or prove manipulation. We will distinguish (A) directly observed market facts, (B) interpretations consistent with those facts, and (C) competing explanations. Terms such as "institutional accumulation", "stop hunt", "spoofing" or "market-maker plan" must never be used as factual labels unless the data genuinely supports them; generally use neutral descriptions such as "persistent aggressive buying with limited price progress".

## Participant groups and differing incentives

Analyse these as possible participant types, not identifiable labels in the dataset:

1. Market makers / liquidity providers: quote both sides, manage inventory and adverse-selection risk, adjust spreads and displayed depth, replenish or withdraw quotes.
2. Large execution desks / institutions: split orders over time, seek liquidity, use passive or aggressive execution, hedge exposure and minimise market impact.
3. Large directional traders: accumulate or distribute exposure, add to winners, reduce risk, or exit when the thesis fails.
4. Arbitrage and basis traders: trade differences between swap, index, mark and related exposures; hedge spot/perpetual or cross-venue risk.
5. Leveraged crowd and forced-flow participants: enter around widely watched levels, use stops, get liquidated, or react to funding and momentum.
6. Other short-horizon liquidity takers: react to volatility, breakouts, order-flow and technical reference levels.

A single observed pattern can have several causes. Do not assign participant identity from aggregate OI, account ratios, book depth or trade flow alone.

## Core hypotheses to test

### A. Quiet accumulation / distribution and low-impact execution
- Persistent signed aggressive flow with unusually low price progress.
- Large traded quantity relative to realised movement and contemporaneous opposing depth.
- Repeated trades at the same price bands while the opposite side replenishes.
- Stable price with rising OI, and whether subsequent price/flow behaviour differs from matched controls.
- Distinguish new risk creation from transfers, hedging and intraday inventory rotation where possible.

### B. Passive absorption and replenishment
- Repeated depletion and restoration at the same price levels.
- Aggressive buyer/seller effort that fails to move price proportionally.
- Whether replenishment persists across multiple seconds/minutes and whether price later accepts or rejects the level.
- Separate normal trades and RPI prints wherever timestamp granularity permits; do not pretend source-separated 1-second flow exists if it does not.

### C. Liquidity display, migration and withdrawal
- Changes in near-touch and deeper book depth, spread, imbalance, microprice and price-level migration.
- Whether liquidity moves away as price approaches, returns after a sweep, or replenishes behind a move.
- Distinguish displayed liquidity changes from executions; public snapshots do not expose every add/cancel event or participant identity.
- Treat spoofing as unproven absent order-level evidence of intent and cancellation behaviour.

### D. Liquidity seeking and crowded-level interactions
- Sweeps of prior highs/lows, session/day levels, volume-profile levels and round-number regions.
- Measure whether price trades through then reclaims, accepts beyond, or accelerates through the level.
- Look for follow-through in signed flow, OI, taker volume, depth and mark/index basis.
- Stops and liquidation clusters are latent; observed sweeps are only proxies, not a map of actual stops.

### E. Position build-up, hedging and delayed price response
- Price stable/ranging while OI rises or positioning ratios diverge.
- Price moving while OI falls, potentially indicating position closure or liquidation rather than new directional conviction.
- Funding and mark/index basis behaviour to distinguish crowded carry/basis pressure from directional flow.
- Test alternative explanations; OI is aggregate and does not reveal whether the new contracts are net bullish or bearish by itself.

### F. Execution sequencing and possible transition to initiative
- Detect sequences: quiet flow/absorption -> opposing depth weakens or stops replenishing -> price accepts through a reference -> directional aggressive flow expands.
- Test whether the transition can be identified before the large price displacement, not retrospectively after it.
- Compare with matched controls and false transitions where the sequence fails.
- Measure lead time, false-positive rate, adverse excursion, and whether a trade could be entered after the evidence without chasing.

### G. Crowd reactions around indicators
- Reuse EXP-0028 indicator conditions only as event-time labels for potentially watched chart levels.
- Determine whether flow, OI, depth, failed progress and subsequent price response differ around those moments.
- Do not use indicator values as strategy triggers or filters. The eventual strategy must be defined from demonstrated market behaviour and structural risk.

## Required measurements

Use the 5-minute timeframe as the primary decision context, 1-minute bars for sequencing/confirmation, one-second book/trade evidence where coverage supports it, and completed 15m/1h/4h context. All higher-timeframe joins must be strictly backward as-of and only use completed bars.

For every event and matched control, record:
- signed trade flow, normal/RPI separation where possible, volume and effort-versus-progress;
- top-1/5/10 and deeper available bid/ask depth, spread, imbalance, microprice and depth recovery;
- price response at 1/5/30/60/300 seconds and 1/5/15/30/60/180 minutes;
- OI level/change, taker buy/sell volume, funding, mark/index basis and account/top-trader ratios with documented availability lag;
- profile POC/VAH/VAL and prior-session/day levels, using only completed causal data;
- event lead time, entry delay, MFE/MAE, adverse excursion, and whether the evidence appeared before or after the move;
- coverage, missing intervals, overlapping events, active days, and data-quality flags.

## Experimental controls and interpretation

1. Freeze definitions and thresholds before outcomes. Use rolling trailing thresholds with current observations excluded.
2. Compare each event with matched non-event controls on same UTC day, time-of-day, volatility, recent return, volume and depth regime.
3. Deduplicate overlapping events and prevent one market episode from being counted repeatedly.
4. Report long and short separately; use medians, quantiles, tails, day-cluster bootstrap intervals and paired control differences.
5. Separate discovery from replay. A visually convincing sequence is not evidence of predictive value.
6. For promising behaviours, replay next-available bid/ask entries with structural invalidation and dynamic exits; include fees, spread, funding, latency, depth/size stress and partial-fill limitations.
7. October 21–31 was already inspected. It is not a pristine holdout. No October result can be called out-of-sample validation. Collect genuinely new dates before promotion.
8. The 1-second book and trade feeds are snapshots/aggregates, not a complete order-event audit trail. Do not claim to observe every cancellation, iceberg, hidden order, stop, liquidation or participant identity.

## First experiment sequence

- EXP-0029A: market-wide quiet accumulation/distribution and effort-versus-progress event catalogue, with strict causal definitions and matched controls.
- EXP-0029B: replenishment/absorption persistence and price-level migration audit, separating what is observed from what is inferred.
- EXP-0029C: position-build-up and derivatives divergence states (price/OI/taker/funding/basis/position ratios), with coverage-aware matched controls.
- EXP-0029D: sequence/transition test — absorption or quiet build-up followed by loss of opposing liquidity and directional acceptance; require evidence available before the move.
- EXP-0029E: only if earlier tests survive, one-second execution replay with structural stops, dynamic targets/trailing and realistic costs.

The order may change only when an audit reveals a data limitation or a prior test invalidates a planned definition. Record every failed, inconclusive and rejected test in the experiment register.

## Success criterion

Success is not proving that "market makers are hunting stops" or predicting an institution's private plan. Success is identifying a reproducible, early, observable sequence that is materially different from matched controls, explaining which competing mechanisms remain plausible, and demonstrating that a behaviour-derived long or short rule can capture the move with acceptable tails and net reward-to-risk after realistic execution costs on genuinely new data.
