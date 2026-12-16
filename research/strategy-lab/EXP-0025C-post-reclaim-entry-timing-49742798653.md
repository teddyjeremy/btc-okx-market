# EXP-0025C — Post-reclaim acceptance and retest entry timing

**Run:** [49742798653](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49742798653)  
**Artifact:** `exp0025c-post-reclaim-entry-timing-49742798653` (artifact ID `16973531226`)  
**Cohort:** Same frozen prior-low sweep/reclaim episodes as EXP-0025B.  
**Decision:** Neither confirmation entry is promoted. The event family remains rejected as a standalone setup.

## 1. Question

EXP-0025B showed that the immediate entry after the five-minute reclaim close was often followed by a return below the reclaimed level. This experiment changed only entry timing. The 0.50 ATR structural stop below the trigger-candle sweep low and the entry-time normal-trade 1h POC target were held constant.

The frozen entry rules were:
1. **Immediate baseline:** first one-second snapshot after the completed 5m reclaim close.
2. **Sustained acceptance:** require 30 consecutive one-second bids at least 1bp above the reclaimed reference. If the condition fails, the count resets. A maximum 10-minute wait applies.
3. **Retest and bounce:** after the trigger, require a bid retest above the reference but within 3bps of it, then enter only after the bid recovers to at least 5bps above the reference. A maximum 10-minute wait applies.

Three consecutive bids below the reclaimed reference invalidate the event before entry. Confirmation is rejected if the required one-second observations are not continuous. Same-close 4h/session/24h reference labels are merged into one market episode, preferring 24h, then session, then 4h.

## 2. Event qualification and missed trades

There were 187 reference labels but 176 unique trigger episodes after simultaneous-reference deduplication.

| Entry rule | Completed development trades | Completed later diagnostic trades | Important skipped events |
|---|---:|---:|---|
| Immediate | 66 | 39 | 59 had no 1h POC above entry; 4 invalid risk; 8 overlaps overall |
| 30s acceptance | 47 | 27 | 41 invalidated below the reclaimed level before entry; 50 had no POC above entry; 4 invalid risk; 7 overlaps |
| Retest and bounce | 22 | 12 | 75 invalidated below the level; 49 had no qualifying retest/bounce within 10m; 14 had no POC above entry; 2 invalid risk; 2 overlaps |

The retest rule was highly selective: only 34 trades completed across both segments. That is not inherently bad, but the later sample is too small for a stable conclusion and its results were poor.

## 3. Results after observed spread crossing and +2bps round-trip stress

The table below is the 0bps-per-side fee case. It already includes observed spread crossing and the extra 2bps round-trip stress.

| Entry rule | Development n / mean / median / win rate / PF | Later diagnostic n / mean / median / win rate / PF |
|---|---|---|
| Immediate | 66 / -3.88bps / -0.36bps / 50.0% / 0.59 | 39 / -1.85bps / +0.00bps / 51.3% / 0.79 |
| 30s acceptance | 47 / -2.60bps / +1.40bps / 53.2% / 0.63 | 27 / -4.17bps / -10.32bps / 44.4% / 0.60 |
| Retest and bounce | 22 / -1.66bps / +0.59bps / 50.0% / 0.82 | 12 / -8.45bps / -14.74bps / 41.7% / 0.29 |

At 2bps per side, the acceptance rule averaged -6.60bps development and -8.17bps later. The retest rule averaged -5.66bps and -12.45bps. The immediate baseline averaged -7.88bps and -5.85bps.

None of the three entry rules produced positive mean net returns in both segments. None had a profit factor above 1 in both segments. The later period was previously inspected and is not an untouched holdout.

## 4. Did waiting improve the entry location?

It did move entries farther above the reclaimed reference, but that did not translate into a robust edge.

| Entry rule | Median delay | Median entry distance above reference (development / later) | Median initial risk (development / later) | Median 1h POC distance (development / later) |
|---|---:|---:|---:|---:|
| Immediate | 1 second | 3.89 / 3.06bps | 14.96 / 13.13bps | 14.75 / 13.50bps |
| 30s acceptance | 30 seconds | 7.05 / 4.94bps | 18.33 / 16.31bps | 14.43 / 13.68bps |
| Retest and bounce | 65.5 / 120 seconds | 5.59 / 5.26bps | 14.80 / 15.61bps | 19.71 / 14.86bps |

The acceptance entry paid a higher price relative to the reference and therefore carried larger initial risk, while the 1h POC objective did not move farther away. The retest entry improved the development target-to-risk geometry somewhat, but that did not persist in the later segment.

The entry wait is not free: the market can move away from the reclaimed level while the trader waits for confirmation. A confirmation rule must improve the probability and quality of the move enough to compensate for that worse entry price.

## 5. What the path says

The 30-second acceptance rule produced more target exits than structural stops in development (25 target, 19 stop, 3 safety-cap exits), but the later segment had 11 target exits, 15 stops and 1 safety-cap exit. The development mean was still negative and the later median was sharply negative.

The retest-and-bounce rule had 11 target exits and 10 structural stops in development, then 5 targets and 7 stops later. The small development sample was close to balanced, but the later average was -8.45bps and the median -14.74bps. It is not a repeatable edge.

All completed trades again had 100% sampled one-second path coverage with a maximum one-second gap. This removes large observed data gaps as an explanation for the result, but it does not solve queue, partial-fill or intrasecond execution uncertainty.

## 6. Decision

**Reject the prior-low sweep/reclaim event as a standalone entry setup in its current definition.**

The immediate entry, 30-second sustained acceptance and retest-and-bounce entries all failed to produce positive net expectancy in both chronological segments under the same stop and 1h POC target. The retest rule was especially weak in the later segment. We should not continue tuning confirmation seconds, retest widths or ATR buffers on this same month; that would be threshold mining.

The evidence says:
- A single 5m close back above a prior low is not sufficient evidence of durable buyer control.
- Waiting for a short acceptance period improves the win rate slightly in development but raises entry risk and does not replicate.
- A retest-and-bounce can improve entry geometry in some cases, but the event sample is too small and later results are poor.
- A 1h POC is a plausible market reference, but not a profitable target by itself.

## 7. Next direction

Do not keep polishing this sweep/reclaim setup. Return to the broader event catalogue and focus on a more direct participant-behaviour question: **when aggressive sellers hit a known support area, does price stop making downside progress while visible bid liquidity persists or replenishes, and does buyer aggression then take over?**

This should be tested from the full-market one-second book path and trade-print flow, not only from 5m candle labels. Separate:
- high sell effort with weak price progress;
- actual traded volume at the same prices;
- visible bid depth that persists or replenishes versus depth that is simply consumed;
- the moment sell pressure fades and buy-side progress begins;
- whether the next 1h POC or another opposing volume node is reachable before the defended area fails.

The purpose is to find an entry near the point where the opponent's pressure stops working, with invalidation close to the defended structure. Do not assume the displayed bid is institutional or that the event is a stop hunt. If the full-market event study does not show a repeatable advantage, reject it too.

**No setup promoted.**
