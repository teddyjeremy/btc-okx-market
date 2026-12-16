# EXP-0030C — exact top-of-book profile-touch replay results

**Status:** completed; no strategy promotion.  
**Runs:** top-of-book extraction [49783281977](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49783281977); replay [49785879781](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49785879781).  
**Artifacts:** top-book artifact 16994165586; replay artifact 16991809794.

## Question

Do touches of causal 1h/4h/24h normal-source volume-profile POC, VAH and VAL levels contain an executable directional edge after the market reaches the level? Can a structural stop combined with a profile target or dynamic trailing exit capture that edge better than comparable non-touch states?

This tests profile references as things other traders may watch. It does not propose adding volume-profile indicators to the user's trading system, and it does not identify who placed any order.

## Data and coverage

The exact top-of-book extraction re-read OKX-native 50-level archives and retained the last exchange-time snapshot in each UTC second:

- 2,678,378 snapshots; 0 invalid quotes.
- First snapshot: 2026-09-30 23:59:59 UTC; last: 2026-10-31 23:59:59 UTC.
- Median and p95 timestamp gap: 1 second; maximum: 21 seconds; 8 gaps greater than 1 second and 7 greater than 2 seconds.
- Fields include observed best bid/ask prices and quantities, midpoint, spread, microprice, and 5/10-level depth.

The replay admitted only complete 180-minute quote paths, with entry no more than 5 seconds after the completed 5m decision bar and no path gap greater than 2 seconds. It used ask to enter longs, bid to enter shorts, and the opposite quote side to exit. This is materially closer to executable pricing than the earlier midpoint-only screens.

## Frozen replay rules

- Event family: normal-source 1h/4h/24h POC, VAH and VAL touches, long and short separately.
- Controls: up to three same-date/time-bucket, same-reference, same-direction controls matched on pre-event volatility, spread, depth, return and range features.
- Initial structural stop: 0.25, 0.50 or 1.00 times the completed event/control 5m candle range beyond its low/high.
- Exit styles: nearest available causal opposing profile reference; trailing stop activates after +1R and trails 0.5R behind the best executable-side price; or target-or-trail.
- 180 minutes is a maximum safety horizon, not a time-based strategy exit.
- Costs: observed bid/ask crossing plus fee sensitivity of 0/1/2 bps per side and extra round-trip slippage of 0/1/2 bps.
- October 1–20 is development. October 21–31 was previously inspected and is diagnostic, not a pristine holdout.

## Replay volume and exclusions

The one-position-at-a-time constraint was applied separately to event and control books for each stop/exit configuration across all profile references. It is deliberately conservative but means same-time touches at multiple references compete for the same slot.

- Event trades: 13,723.
- Control trades: 16,559.
- Paired event/control configuration rows: 1,714.
- Skipped candidate rows: 232,707; 229,515 were overlapping positions, 3,061 failed the path-gap rule, 66 had invalid bar/entry values and 65 had invalid risk.

The very large overlap count is not evidence that the raw event catalogue is small; it reflects the conservative one-position replay and many reference/configuration combinations. Results are conditional on the events that survived that rule.

## Main result: standalone event trades

At **1 bp fee per side plus 1 bp extra round-trip slippage**, event-trade mean net returns were negative for 17 of 18 stop/exit/split combinations. The one positive cell was the 1.00-range trailing-stop configuration in the already-inspected later segment: 206 trades, mean +0.75 bps, median +3.00 bps, win rate 53.4%, profit factor 1.06, average win/loss 0.92, and p10 -38.33 bps. Its daily block 95% interval for mean return was [-2.62, +6.80] bps. It is not robust evidence of an edge.

The best development mean at those costs was still negative. For example, the 0.25-range target-or-trail configuration had 1,695 trades, mean -2.97 bps, median -0.70 bps, win rate 44.1%, profit factor 0.53 and p10 -19.51 bps. The 0.25-range trailing configuration had 841 trades, mean -4.12 bps and profit factor 0.61.

Across all 18 event configurations:
- With zero fee and zero extra slippage, 11/18 development/later cells had positive means, but the best profit factor was only 1.32 and the best average win/loss was 1.13.
- At 1 bp per side and no extra slippage, only 1/18 cells had a positive mean.
- At 1 bp per side plus 1 bp extra round-trip slippage, only 1/18 had a positive mean.
- At 2 bps per side plus 2 bps extra round-trip slippage, none had a positive mean.

The positive no-cost cells are not executable strategy evidence. None approaches the desired reward/risk profile.

## Matched-control result: some relative information, no stable tradable edge

The event-minus-matched-control comparison is more informative than the event returns alone, but remains exploratory because there are many overlapping reference families and configurations, and no multiplicity correction.

Daily-cluster bootstrap results for selected paired configurations:

| Stop buffer | Exit style | Segment | Paired rows | Mean event minus control | Daily bootstrap 95% interval |
|---:|---|---|---:|---:|---:|
| 0.25 range | Trail | Oct 1–20 | 100 | +4.98 bps | [+0.59, +10.51] |
| 0.25 range | Trail | Oct 21–31 | 73 | +3.12 bps | [-1.18, +6.21] |
| 0.50 range | Trail | Oct 1–20 | 57 | +5.79 bps | [-5.59, +23.28] |
| 0.25 range | Target-or-trail | Oct 1–20 | 267 | +2.16 bps | [+0.41, +4.61] |
| 0.25 range | Target-or-trail | Oct 21–31 | 145 | -0.03 bps | [-3.55, +4.16] |
| 0.50 range | Target-or-trail | Oct 1–20 | 188 | +2.01 bps | [-0.36, +5.34] |

The development-segment relative advantage for a few configurations does not persist convincingly in the already-inspected later segment. More importantly, a positive event-minus-control difference does not make the event strategy profitable: the standalone event trades remain net negative in the relevant cost cases.

## Interpretation for participant behaviour

A volume-profile level is a public reference point and may attract resting orders, profit-taking, breakout entries, stop placement and mean-reversion interest. But a touch alone does not reveal which participant is acting, whether liquidity is genuine, or whether a market maker is absorbing flow.

The replay supports a narrower conclusion: the mere fact that price touches a watched profile level is not enough. A potentially useful setup would need a second-stage event test, for example:

1. Did aggressive buying/selling arrive at the level?
2. Did price progress in the aggressor's direction, or was there effort without progress?
3. Did best bid/ask depth replenish, remain stable, or withdraw after the touch?
4. Did the next completed 5m bar accept beyond the level, reject it, or reclaim it?
5. Did OI and positioning corroborate the move? OI/positioning are hourly and begin only from 13 October, so they cannot be used as intraminute confirmation and are unavailable earlier.
6. Did the same footprint outperform matched controls in both segments after realistic execution costs?

This is how we move from “other traders watch this line” to evidence about how their competing actions interact.

## Limitations

- One-second snapshots are observed quotes, not guaranteed queue position, fill size or market impact.
- No queue priority, latency, partial-fill simulation, depth-walk impact, user-specific fee tier or funding cashflows.
- The profile target is the nearest available opposing causal profile reference; a target may be absent.
- The 180-minute cap is a replay safety bound.
- Multiple event/reference families and configurations were tested; confidence intervals shown are exploratory, not multiplicity-adjusted.
- October 21–31 is not untouched validation.
- Top-of-book quote coverage extends later on October 31 than the trade-derived 5m panel; the replay still requires a corresponding event/control decision bar and complete subsequent quote path.

## Decision

**No profile-touch rule is promoted.** Keep profile levels as context for opponent behaviour, not as standalone entries. Next test the interaction between a profile touch and the sequence of aggressive flow, price progress, depth replenishment/withdrawal, failed acceptance/reclaim, and (only when hourly observations exist) OI/positioning. Require matched controls, exact quote-side replay, dynamic structural exits, daily-cluster uncertainty, cost stress, and later untouched validation.
