# EXP-0024A — First full-market behavioural event catalogue findings

**Run:** [49595663044](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49595663044)  
**Artifact:** `exp0024-behavioural-event-catalogue-49595663044` (artifact ID `16906966439`)  
**Input:** EXP-0014 completed five-minute full-market panel; 8,800 rows.  
**Status:** Discovery only. No setup is promoted.

## What was actually processed

The independent workflow completed successfully. It generated:
- 22,931 raw event triggers.
- 3,500 deduplicated same-family episodes.
- 1,977 episodes in October 1–20 development.
- 1,523 episodes in October 21–31, a previously inspected diagnostic segment, not a pristine holdout.

The main episode families were:

| Family | Episodes |
|---|---:|
| Ask liquidity withdrawal | 456 |
| Ask liquidity replenishment | 453 |
| Bid liquidity replenishment | 452 |
| Bid liquidity withdrawal | 448 |
| Price up / OI up states | 338 |
| Price down / OI up states | 334 |
| Price up / OI down states | 282 |
| Price down / OI down states | 276 |
| Sweep/reclaim prior low (long) | 187 |
| Sweep/reclaim prior high (short) | 186 |
| Aggressive effort / weak price progress | 71 |
| Failed 24h breakout (short) | 12 |
| Aggregate account/top-position divergence | 4 |
| Failed 24h breakdown (long) | 1 |

The workflow's event families are not all equally well observed. The four aggregate-positioning episodes and the failed-breakdown singleton are too sparse to support a directional conclusion. The 5m price/OI states are broad context states, not precise entries: both directions were recorded for each state deliberately so we do not impose a story on the data.

No volume-profile cross/reclaim family appears in this run because the independent EXP-0014 input did not yet contain EXP-0023 profile columns. Those events must be added only after the profile panel is validated.

## First result worth following: prior-low sweep and reclaim

A 5m candle traded below a previously known low and closed back above that same low. The event trigger is the completed reclaim close. This is a candidate sign that sellers pushed price through a reference but could not keep it below; it does **not** prove that stops were triggered or that a particular institution was absorbing orders.

For the prior-low sweep/reclaim long episodes, the fixed-horizon outcomes after the catalogue's spread approximation plus 2bps extra stress were:

| Horizon | Oct 1–20: n / mean / median / win | Oct 21–31: n / mean / median / win |
|---|---|---|
| 5m | 118 / -1.67bps / -1.51bps / 40.7% | 68 / -6.25bps / -3.18bps / 41.2% |
| 15m | 116 / +1.43bps / -0.36bps / 49.1% | 66 / -6.21bps / -2.45bps / 42.4% |
| 30m | 115 / +1.53bps / -1.77bps / 43.5% | 65 / -5.80bps / -3.09bps / 46.2% |
| 60m | 113 / +5.74bps / +1.80bps / 52.2% | 63 / +0.94bps / +1.71bps / 55.6% |
| 180m | 108 / +11.80bps / +8.87bps / 55.6% | 60 / -5.47bps / -1.25bps / 48.3% |

The 60m row is the only horizon among these that has a positive mean and median in both chronological segments. That is a reason to inspect the *path*, not a reason to trade it. Its downside is substantial: the 10th-percentile net outcome was -45.59bps in development and -43.12bps later. Median maximum adverse excursion was -25.51bps and -20.32bps, while median favourable excursion was +21.95bps and +23.66bps. A fixed 60m exit is not a proposed strategy; the data instead says that entry timing and how the trade is protected/paid matter greatly.

The 180m development mean is not repeatable in the later segment. This is direct evidence against treating a longer fixed hold as automatically better.

## Reference-level breakdown changes the interpretation

Most prior-low sweep episodes were sweeps of the prior 4h low:

- Development: 86 episodes across 19 dates; 60m mean +5.67bps, median +1.57bps, win rate 50%.
- Later diagnostic segment: 46 episodes across 11 dates; 60m mean -5.98bps, median +1.39bps, win rate 47.8%.

The prior-UTC-session-low subset is smaller and highly date-concentrated:

- Development: 24 episodes across 6 dates; 60m mean +2.53bps, median -3.87bps.
- Later: 23 episodes across 5 dates; 60m mean +14.79bps, median +26.38bps.
- However, nine later episodes occurred on October 26 and averaged +37.81bps. Removing that single date, the remaining 14 later episodes averaged -2.48bps.

So the apparent prior-session-low strength in the later segment is a one-day cluster, not a stable result. It must not be promoted.

## Other event families: no clean standalone edge

### Prior-high sweep/reclaim shorts

Development 60m: 118 valid outcomes, +3.38bps mean, +1.36bps median, 52.5% wins.  
Later diagnostic segment 60m: 54 valid outcomes, -7.15bps mean, -1.08bps median, 50% wins.

The direction that looked mildly positive in development deteriorated later. At 180m, development mean was +10.94bps but later mean was approximately flat (-0.06bps) with a -7.17bps median. This is not a stable standalone short.

### Liquidity withdrawal and replenishment

The four near-touch depth-change families generated many episodes, but their 60m results did not reproduce consistently. For example, ask-depth withdrawal with a long interpretation averaged +0.49bps in development and -4.81bps later; bid-depth replenishment with a long interpretation averaged -2.60bps and -5.66bps. These are coarse 5m depth-change proxies. They do not distinguish order cancellation from consumption, and a depth change alone is not proof of defence or intent.

### Aggressive effort with weak progress

The catalogue labels unusually high absolute signed flow combined with weak directional candle progress. Samples were small (16 short episodes in development and 11 later; 29 long in development and 15 later). The short-side 60m development mean was +2.77bps but later was -18.34bps. The long side was negative in both segments (-3.71bps and -6.29bps). The current proxy is not yet a validated absorption detector; it needs 1m flow and book-path evidence.

### Price/OI states

All four quadrants were recorded both long and short. None produced a clean, consistent directional rule across the two chronological segments. OI is partially covered and the state rows overlap heavily in time; these should be used as context for independent events, not treated as independent trades.

### Failed breakouts and aggregate positioning divergence

There were only 12 failed-breakout episodes, one failed-breakdown episode, and four aggregate positioning-divergence episodes. These are catalogue entries, not adequate samples for performance claims. Positioning data is a public cohort aggregate and does not identify institutions.

## Important implementation and interpretation limitations

1. **Not a non-overlapping replay.** Forward outcomes overlap. The 3,500 rows are same-family episode-deduplicated, but the same market move can still appear under multiple event families.
2. **No 1m entry/exit replay yet.** The trigger is a completed 5m close. The next executable observation, bid/ask path, stop ordering, target ordering and dynamic exit have not been simulated.
3. **Fixed-horizon MFE/MAE are diagnostics.** They do not establish that an exit could have captured the full excursion.
4. **Profile events are absent.** EXP-0023B must finish and pass its causal coverage checks before profile levels can be incorporated.
5. **No exact liquidation or participant identity feed.** Sweep/reclaim labels identify price behaviour around observed reference levels, not actual stop or liquidation executions.
6. **Depth-change labels are proxies.** Five-minute averages cannot identify exact cancellations, replenishment intent or queue position.
7. **October 21–31 is already inspected.** It is diagnostic replication only; collect new dates for validation.
8. **Tail risk dominates the attractive averages.** Positive mean does not equal high reward-to-risk. Downside tails, adverse excursion and day concentration must be central to selection.

## Decision and next experiment

**No setup promoted.** The first candidate worth reconstructing is the **prior-low sweep/reclaim long**, with prior-4h-low and prior-UTC-session-low kept as distinct reference types. The prior-session-low result is explicitly not trusted because of its October 26 concentration. The prior-high short is not carried forward as a standalone candidate because its later-segment 60m result reversed.

Next, use the original 1m candle archive and the available one-second/order-book observations to reconstruct each frozen sweep event from the next executable observation. Measure:
- entry delay and actual spread at entry;
- 1m path from entry through 180m;
- structural invalidation beyond the swept/reclaimed level, with a volatility buffer known at entry;
- time to first 1R/2R/3R, MFE, MAE and giveback;
- dynamic trailing exits when price progress stalls or opposing flow/liquidity returns;
- conservative stop-first handling whenever bar data cannot establish whether stop or target came first;
- non-overlapping one-position-at-a-time replay and 0/1/2bps-per-side fee sensitivity.

The 60m fixed-horizon result is only a comparison benchmark. Dynamic structure/behaviour should determine the exit; 180m is a hard maximum research window, not the exit signal.
