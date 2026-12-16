# EXP-0025B — One-second sweep/reclaim structural and dynamic exit replay

**Corrected run:** [49742033250](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49742033250)  
**Artifact:** `exp0025b-sweep-reclaim-dynamic-exits-49742033250` (artifact ID `16972666735`)  
**Event source:** Frozen EXP-0024A prior-low sweep/reclaim episodes.  
**Execution source:** EXP-0007 one-second joined market/book observations.  
**Decision:** No exit configuration is promoted. The immediate 5m reclaim entry did not produce positive net expectancy under any tested exit family.

## 1. What was replayed

The catalogue contained 187 prior-low sweep/reclaim labels. Eleven labels shared a completed 5m trigger timestamp with another reference-level label. The corrected replay merged simultaneous labels into one market episode, preferring the broadest reference (24h, then UTC session, then 4h) and retaining the coincident references for audit. This produced 176 unique trigger episodes.

For each configuration:
- Entry was the first one-second snapshot strictly after the completed 5m reclaim close. All 854 completed configuration trades entered after exactly one second.
- Long entry used estimated ask; long exit used estimated bid, derived from sampled midpoint and spread.
- One position at a time per configuration. Signals arriving before the prior position exited were skipped.
- The 180-minute limit was a hard safety cap, not the primary exit.
- The path had 100% sampled one-second coverage for every completed trade: maximum observed gap was one second, with no path gaps over one second.
- Costs included observed spread crossing plus 2bps extra round-trip stress. Fee sensitivities were 0, 1 and 2bps per side. Funding was excluded.

This is a sampled visible-book execution proxy, not a guarantee of fills at the displayed bid/ask. It does not model queue position, partial fills, order-induced impact or exact intrasecond price sequence.

## 2. Exit families tested

| Configuration | Initial protection / objective |
|---|---|
| 0.25 ATR + 1h POC | Stop below trigger-candle sweep low by 0.25 × completed-trigger ATR(14); target at entry-time normal-trade 1h POC |
| 0.50 ATR + 1h POC | Same with 0.50 ATR buffer |
| 1.00 ATR + 1h POC | Same with 1.00 ATR buffer |
| 0.50 ATR + 1h VAH | 0.50 ATR structural buffer; farther 1h value-area-high objective |
| 0.50 ATR + 4h POC | 0.50 ATR structural buffer; farther 4h POC objective |
| Reclaim-loss + 1h POC | 0.50 ATR structural backstop plus exit after three consecutive one-second bids below the reclaimed reference |
| Dynamic trail | 0.50 ATR structural backstop; activate after +1R favourable movement, then trail the high-water bid by 0.50R |

The ATR buffer was frozen from the completed trigger candle. The trailing stop only tightened; it never loosened the initial structural stop. Profile targets were known at entry and were only used when above entry.

## 3. Results after spread crossing and +2bps round-trip stress

The following table shows the 0bps-per-side fee case. It is already net of observed spread crossing and the additional 2bps round-trip stress; exchange fee sensitivity is separate.

| Exit configuration | Development trades | Development mean / PF / win rate | Later diagnostic trades | Later mean / PF / win rate |
|---|---:|---:|---:|---:|
| 0.25 ATR + 1h POC | 68 | -3.19bps / 0.61 / 45.6% | 39 | -0.83bps / 0.89 / 46.2% |
| 0.50 ATR + 1h POC | 66 | -3.88bps / 0.59 / 50.0% | 39 | -1.85bps / 0.79 / 51.3% |
| 1.00 ATR + 1h POC | 65 | -5.68bps / 0.52 / 55.4% | 38 | -3.06bps / 0.71 / 57.9% |
| 0.50 ATR + 1h VAH | 91 | -1.63bps / 0.85 / 48.4% | 56 | -2.62bps / 0.78 / 44.6% |
| 0.50 ATR + 4h POC | 83 | -1.24bps / 0.90 / 45.8% | 46 | -8.30bps / 0.35 / 32.6% |
| 3-second reclaim loss + 1h POC | 73 | -1.93bps / 0.66 / 28.8% | 40 | -2.88bps / 0.48 / 20.0% |
| Trail after +1R, 0.50R giveback | 93 | -2.25bps / 0.84 / 48.4% | 57 | -1.91bps / 0.85 / 43.9% |

Every configuration had negative mean net return in both chronological segments, even before adding exchange fees. None had profit factor above 1 in both segments. The 4h POC objective was particularly poor in the later period. The apparently better development 4h POC result did not replicate.

At the 2bps-per-side fee sensitivity, the dynamic trail averaged -6.25bps in development and -5.91bps later. The 0.50 ATR + 1h VAH configuration averaged -5.63bps and -6.62bps. No tested configuration approaches the desired reward-to-risk profile.

## 4. What the path says about the reclaim itself

The strongest behavioural observation is that many immediate reclaims did not hold.

Under the three-consecutive-second reclaim-loss configuration:
- Development: 50 of 73 trades exited because bids returned below the reclaimed reference; only 22 reached the 1h POC target, and one reached the 180m safety cap.
- Later diagnostic segment: 32 of 40 exited on reclaim loss; seven reached the 1h POC target, and one reached the safety cap.

That is 68.5% and 80.0% of trades respectively exiting on loss of the reclaimed level. The median holding time was only about 3.0 minutes in development and 1.4 minutes later. This does not mean all these events were stop hunts; it means the close-back-above reference was often not followed by sustained acceptance.

With the 0.25 ATR structural stop and 1h POC objective:
- Development: 29 target exits, 36 structural-stop exits, 3 safety-cap exits.
- Later: 17 target exits, 21 structural-stop exits, 1 safety-cap exit.

The 1h POC was reached in only about 43% of completed trades once the actual one-second path and stop ordering were considered. This is lower than the earlier 5m MFE reach statistic because the one-second replay recognises when the structural stop is hit first. The difference is important: a future high touching a target does not mean a real trade could have held on to reach it.

The 1h VAH target produced more target exits because it was available above entry more often and farther away, but its mean net outcome was still negative. The 4h POC target was too distant in the later segment.

## 5. Why the dynamic trail did not rescue the setup

The trail activated only after price moved +1R in favour, then followed the high-water bid with a 0.50R giveback allowance. It exited through the trailing stop on 43 development trades and 25 later trades. The initial structural stop still exited 48 development and 31 later trades before the trail could protect them; two and one trades respectively reached the maximum-hold cap.

The trail therefore did capture some moves after they had progressed, but too many events failed before reaching +1R and the remaining winners did not compensate for the losing trades. This is not evidence that trailing stops are useless in general; it is evidence that a trailing stop cannot repair a weak entry event by itself.

## 6. Entry risk and payoff

Median initial risk varied materially by exit design:
- 0.25 ATR + 1h POC: approximately 11.9bps.
- 0.50 ATR + 1h POC: approximately 13.9bps.
- 1.00 ATR + 1h POC: approximately 20.6bps.
- 0.50 ATR + 1h VAH: approximately 17.1bps.
- 0.50 ATR + 4h POC: approximately 16.6bps.

Widening the stop increased the chance of surviving noise, but also increased the amount at risk and did not create positive expectancy. The 1.00 ATR version had the highest win rate among the POC variants but a poor average win/loss ratio and the worst mean result. A higher win rate is not automatically a better strategy.

The three-second reclaim-loss exit produced a larger average winner than average loser, but its win rate was too low; its profit factor remained below 0.66 in development and below 0.49 later. This is another example of why win/loss ratio alone is insufficient.

## 7. Decision

**Reject the immediate-entry prior-low sweep/reclaim rule in its current form. Do not promote any stop/target configuration.**

The key failure appears before the take-profit decision: the 5m close-back-above level frequently fails to attract sustained buying or acceptance. The first entry at the next one-second snapshot is too early or too optimistic for a large share of events.

Do not respond by searching dozens of ATR multipliers or indicator filters. The next test should examine the observed post-reclaim sequence and entry timing:
1. How often does price revisit the reclaimed level after the trigger?
2. Does it hold above the level, or does it repeatedly trade below it?
3. Does a second reclaim after a retest show stronger positive price progress per unit of aggressive buying?
4. Does waiting for sustained acceptance reduce false entries enough to compensate for worse entry price?
5. Can the trade enter close to the reclaimed level, so structural invalidation is nearby and the 1h POC remains a worthwhile objective?

A small, predeclared entry-timing experiment should compare immediate entry with a retest-and-hold confirmation and a sustained-acceptance confirmation. It must preserve the same event cohort, use next-observation ask entry, one position at a time, and the same fee/slippage stresses. The October later segment remains diagnostic only; new dates are needed for validation.

**No setup promoted.**
