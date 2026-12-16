# EXP-0025A — Volume-profile context for behavioural events

**Run:** [49741439781](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49741439781)  
**Artifact:** `exp0025a-profile-event-interactions-49741439781` (artifact ID `16972189787`)  
**Inputs:** EXP-0023B causal profile features and EXP-0024A frozen event episodes.  
**Decision:** Profile features are useful context and potential profit-reference levels, but no profile-conditioned entry is promoted.

## 1. Profile construction and integrity

EXP-0023B completed successfully in [run 49595331571](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49595331571). It processed 12,250,798 minute-price-source aggregate rows representing 72,065,031 original trades and generated 8,800 completed-five-minute profile rows with 392 columns.

The profile timing rule is causal: at a five-minute close t, only completed minute buckets with timestamps strictly before t enter the profile. Rolling windows use [t-W, t). Normal public trades (source 0), RPI (source 1) and combined volume are separate. Quantities remain in native exchange units; no BTC/USD conversion is assumed.

Validation performed independently on the downloaded output:
- 8,800 rows and 8,800 unique close timestamps; zero duplicate timestamps; monotonically increasing time.
- All 3,500 EXP-0024A event episodes joined to a profile row; zero unmatched trigger timestamps.
- Normal + RPI = combined total, buy and sell quantities for every valid window, with maximum absolute reconciliation errors below 6e-9 native units (floating-point rounding).
- The minimum computed normal-trade 70% value-area share was at least 0.7000000 in each valid window.
- 1h and 4h profiles were valid on all 8,800 rows.
- 24h profiles were valid on 8,609 rows (97.83%): the first 16 hours lack a complete 24-hour history.
- UTC-session profiles were valid on 8,795 rows (99.94%); the five invalid observations are exactly at UTC midnight, when the new session has no completed minutes yet.
- Previous-day profiles were valid on 8,508 rows (96.68%); they are withheld until a complete prior UTC day exists.

The final eight hours of October are missing in the source archive, not zero volume. No profile is created for those missing hours. HVN/LVN are exploratory smoothed local extrema and must not be called institutional orders, stop pools or liquidation levels.

## 2. The prior-low sweep/reclaim event with profile context

The frozen EXP-0024A event definition remains unchanged: the completed 5m candle trades below a previously known low and closes back above that same reference. The trigger is the completed reclaim close. We analysed the 187 deduplicated prior-low sweep episodes; 113 development and 63 later episodes had a valid 60m outcome. The later segment was previously inspected and is not an untouched holdout.

Baseline 60m results, after the catalogue's spread approximation plus 2bps stress:
- Development: n=113, mean +5.74bps, median +1.80bps, 52.2% positive, 10th percentile -45.59bps.
- Later diagnostic segment: n=63, mean +0.94bps, median +1.71bps, 55.6% positive, 10th percentile -43.12bps.

The adverse tail is large compared with the median outcome. A positive average does not make this a high reward-to-risk trade.

## 3. Profile levels as possible profit references

We measured whether the profile level was above the event close and whether the 5m forward maximum favourable excursion (MFE) reached that level within 60 minutes. This is a path-reach diagnostic only; it does not establish that the target was reached before a stop, that a limit order would fill, or that the market could be exited at the displayed price.

| Normal-trade profile level above event close | Development: median distance / MFE reached | Later diagnostic: median distance / MFE reached |
|---|---:|---:|
| 1h POC | 14.51bps / 64.6% (n=79) | 11.76bps / 59.1% (n=44) |
| 1h VAH | 23.93bps / 49.1% (n=110) | 21.77bps / 48.4% (n=62) |
| 4h POC | 30.43bps / 34.3% (n=102) | 29.89bps / 33.3% (n=54) |
| 4h VAH | 55.27bps / 18.4% (n=114) | 51.53bps / 15.6% (n=64) |
| 24h POC | 43.29bps / 24.2% (n=95) | 26.53bps / 43.4% (n=53) |
| 24h VAH | 116.41bps / 9.6% (n=114) | 97.16bps / 4.5% (n=67) |
| Previous-day POC | 102.10bps / 13.6% (n=88) | 100.31bps / 13.0% (n=54) |

The 1h POC is the most plausible first opposing traded-volume reference to test as an initial profit objective: it was above the event close in a substantial fraction of cases, its median distance was around 12–15bps, and 59–65% of the eligible MFE paths reached it. The 1h VAH was farther away and reached in about half the eligible paths. The 4h and previous-day levels are farther objectives and were reached less often.

This does **not** establish that the 1h POC is a profitable take-profit. It is only a sensible, pre-existing market reference to include in the next one-second replay. The replay must check the order of target and stop touches, actual bid/ask, delay, and whether price stalls or rejects at the level.

## 4. Profile-conditioned entry filters did not replicate

We calculated profile-feature quartile cut-points using development events only, then applied the same cut-points to the later diagnostic segment.

Several development patterns failed to repeat:
- **1h POC distance:** development Q2 (cut-points -19.36, -6.10 and +6.39bps) had n=29, mean +14.05bps and median +16.49bps. The same Q2 later had n=19, mean -5.41bps and median -0.46bps.
- **1h normal-trade delta ratio:** development Q3 had n=29, mean +11.31bps; later Q3 had n=15, mean +5.56bps, but other quartiles moved substantially and downside tails remained large.
- **4h normal-trade delta ratio:** development Q2 had n=29, mean +18.67bps; later Q2 had n=8, mean -25.75bps. This is a clear reversal in a small sample.
- **24h value location:** development Q1 had n=30, mean +25.07bps; later Q1 had n=9, mean -8.51bps. The apparent development advantage did not carry forward.

The same broad lesson applies to other tested profile variables: value location, POC distance, profile concentration and delta do not yet give a stable rule for deciding which sweep-reclaim events to enter. We will not add them as blind filters.

## 5. Normal-versus-RPI delta divergence: a useful question, not an edge

For the 1h profile, episodes where normal public-trade delta was negative while RPI delta was positive had:
- Development: n=31, mean +11.78bps, median +4.89bps, 64.5% positive.
- Later diagnostic segment: n=17, mean -17.07bps, median -10.49bps, 35.3% positive.

The opposite divergence had only 13 development and 9 later events, with results also changing materially between segments.

This is precisely why the sources must stay separate, but it is not a tradable signal. The divergence could reflect different trade populations, volume composition or market conditions; it does not identify a hidden institution or its intention. A larger, genuinely new sample is required.

## 6. What we learned about the market

A volume profile is a map of where executed volume accumulated, not a map of resting stop orders. It helps answer different questions:
- Is price below, inside or above the recent traded-value area?
- Is the nearest high-volume reference close enough to be a realistic first objective?
- Is price approaching a well-traded area where acceptance or rejection may occur?
- Do normal public trades and RPI show similar or different volume distributions and delta?

For the sweep/reclaim event, the 1h POC looks more realistic as a first objective than distant 4h/24h value-area extremes. But the event's severe adverse excursions mean we must first determine whether a stop based on the actual sweep low and a volatility buffer can survive normal retests without allowing unacceptable losses.

## 7. Next experiment: event-aware one-second path replay

Carry forward only the frozen prior-low sweep/reclaim family for path reconstruction. Do not promote a profile quartile filter.

For each event:
1. Enter at the first valid one-second snapshot after the completed 5m reclaim close, using the observed ask for a long entry.
2. Define initial risk from the sweep-low structural invalidation plus a volatility buffer known at entry. Compare predeclared buffer sizes; do not choose the best after seeing outcomes.
3. Use the 1h POC as the first candidate objective when it is above entry; use the 1h VAH as a separate farther-objective comparison. Keep 4h POC as a secondary extension objective, not the default.
4. Reconstruct the full one-second bid/ask path. Record whether invalidation or objective is touched first, path gaps, latency, MFE, MAE and giveback.
5. Test a causal trailing rule only after favourable movement: protect the trade when price progresses and tighten protection when progress stalls or the original reclaimed level is lost.
6. Replay one position at a time, deduplicate overlapping event episodes, and apply 0/1/2bps-per-side fee sensitivity plus the existing extra round-trip stress.

A fixed 60-minute close remains a benchmark only. The objective is to test whether structure and participant response can manage the position, not to replace the strategy with another timer. The October 21–31 segment is diagnostic; genuinely new dates are required for validation.

**No setup promoted.**
