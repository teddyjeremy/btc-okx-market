# EXP-0032 — aggressor effort, price progress and opposing-depth response

**Run:** [49821416958](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49821416958), successful.  
**Artifact:** 17011762128.  
**Decision:** exploratory only; no setup promoted.

## Question

When aggressive buyers or sellers transact in unusually large size, does price move in their direction? Does visible opposing-side depth replenish? Do those combinations add information beyond matched prior market conditions?

## Method and coverage

- Full EXP-0014 5m panel: 8,800 rows.
- Causal past-only rolling thresholds: 288 completed 5m bars (24h), minimum 96 bars.
- Flow absolute-value q75/q90; aggressor-aligned price progress q25/q50.
- Buyer aggression paired with ask 10-level depth change; seller aggression paired with bid 10-level depth change. Positive depth change is called a replenishment proxy only.
- 16 event definitions, 409 unique event timestamps, 832 event-group/timestamp identities and 9,744 matched outcome rows.
- Up to three same-date/same-half-hour controls, at least ten minutes apart, matched on one-bar-lagged volatility, spread, depth, prior returns, ATR, range position, EMA distance, flow z-score, funding and mark/index basis.
- Outcomes are EXP-0014 spread-crossed +2bps stress estimates, not exact fills. They exclude account fees, funding cashflows and impact.

## What the results say

The results do **not** support one simple rule such as “large buyer flow + little price progress = bullish absorption” or its mirror image.

The same broad footprint changes meaning with the depth response and the sample segment. Some subgroups show an event-minus-control difference in one direction, while other subgroups show the opposite. Several apparent significant rows have only two to five active dates. More importantly, the q75 group includes q90 events and the q50 progress group includes q25 events. The 16 groups are therefore nested and overlap at the same timestamps. The reported BH-adjusted q-values do not make those overlapping definitions independent evidence.

The 180-minute non-overlap sensitivity was applied separately inside each group, not globally across all groups. It therefore does not remove overlap between nested groups. Treat the many small q-values as exploratory flags, not confirmation.

### Case-study clue, not a rule

The later October diagnostic segment contained a small cluster of high buyer aggression with very low aggressor-aligned progress and no positive ask-depth change. Some long-side event-minus-control estimates were positive at 30–180m. But the event sample was only a few timestamps/dates, the segment was already inspected, and the effect did not consistently reproduce in development. This could reflect hidden demand, offsetting seller flow, hedging, book sampling or another regime-specific effect. It is not proof of institutional absorption.

### Interpretation

- Aggressor flow tells us who crossed the spread, not who ultimately controls the position.
- Low price progress can indicate opposing liquidity, but can also reflect hedging, arbitrage, offsetting flow or aggregation across the 5m bar.
- A positive depth change is a visible-book replenishment proxy. It cannot tell us whether the displayed liquidity was a market maker, whether orders were cancelled/executed, or whether hidden liquidity existed.
- OI is hourly context, partial from 13 October; it cannot resolve the intrabar sequence.

## Related completed evidence — integrate, do not treat as separate standalone signals

1. **EXP-0030B profile references:** ordinary profile-touch effects were small in broad matched samples. Some exact 1h/4h VAL/VAH directional subgroups showed larger discovery differences, but they were not multiplicity-adjusted and require replay.
2. **EXP-0030C exact top-of-book replay:** 2,678,378 one-second snapshots from OKX native 50-level archives, zero invalid quotes; median and p95 quote gap 1s, maximum 21s. This supplies observed best bid/ask, not guaranteed fills.
3. **EXP-0030C replay:** for the broad 0.25-candle-range stop and target-or-trail configuration, 1,695 development trades averaged +0.03bps before fee/slippage sensitivity and 922 later diagnostic trades averaged +0.36bps. With 1bps fee per side plus 1bps extra round-trip slippage, means were -2.97bps and -2.64bps; profit factors 0.53 and 0.59. With 2bps per side plus 2bps extra round-trip slippage, means were -5.97bps and -5.64bps; profit factors 0.28 and 0.32. Median hold was short (~2.7 minutes) and average win/loss was below 1. The profile-touch family, as replayed, does not meet the user's reward/risk objective.
4. **EXP-0031A/B:** after hourly de-duplication, price-down/OI-up had no stable matched advantage; forced-flow proxy fell to five events; failed-upside-breakout short was interesting but only 15 development events over three dates, and its later segment had only two events. Aggressive-flow/low-progress showed later-segment effects that did not reproduce in development.
5. **Earlier flow acceleration work:** persistent escalating signed flow had a stronger initial one-second move but more negative subsequent acceleration than isolated flow. This warns against chasing a late acceleration print; it does not identify the participant or guarantee a reversal.
6. **Depth and absorption audits:** static depth imbalance was unstable; visible depth contraction/recovery alone did not identify market-maker withdrawal or stop hunting. Event-level absorption evidence remained inconclusive.

## Decision

No EXP-0032 combination is promoted. The evidence so far says that **sequence and context matter more than the indicator or footprint alone**. We should test one integrated event path rather than continue mining isolated indicators:

1. Establish 5m regime/context: trend, range, volatility expansion/compression and causal 1h/4h/24h profile location.
2. Identify a meaningful event: prior high/low sweep, failed breakout, profile boundary test, or strong directional expansion.
3. Read the opponent footprint: aggressor side and size, price progress, opposing depth response, and whether pressure persists or decelerates.
4. Add only available corroboration: hourly OI/positioning, funding and basis, preserving their true cadence and missing coverage.
5. Require a structural response: rejection/reclaim, acceptance beyond the level, retest hold/failure, or a clear change in aggressor progress.
6. Enter on exact quote-side price, set structural invalidation, then test dynamic target/trailing rules and adverse excursions. A time limit is only a safety cap, not the exit thesis.

Next experiment must make event groups mutually exclusive (q75–q90 vs q90+, progress q25 vs q25–q50), enforce global event non-overlap, require a minimum number of independent UTC dates before inferential statistics, and reserve untouched later dates for validation. The profile-touch replay's cost sensitivity is a warning: a gross or near-zero edge is not enough.
