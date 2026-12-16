# EXP-0026C — One-second execution replay of confirmed sell-absorption longs

**Run:** [49744608967](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49744608967)  
**Artifact:** `exp0026c-absorption-one-second-replay-49744608967` (artifact ID `16973701995`)  
**Cohorts:** Strictly deduplicated long confirmed sell-absorption events versus unconfirmed setup controls from EXP-0026B.  
**Decision:** No setup promoted. The trailing configuration is marginal before fees but does not survive fee sensitivity and downside-tail requirements.

## 1. What was replayed

The event cohort was deduplicated at the setup stage before confirmation assignment:
- Long confirmed: 60 development / 27 later diagnostic episodes.
- Unconfirmed setup controls: 178 / 84.

Entry occurred at the first one-second observation strictly after the next completed one-minute close. Long entries used the reconstructed ask and exits used the reconstructed bid from the one-second midpoint and spread. One position at a time was enforced separately for each cohort and configuration.

The structural stop was placed below the low of the five completed one-minute bars ending at the setup minute. The volatility buffer was a predeclared 0.25 or 0.50 fraction of that five-minute setup-window range, with a 1bp minimum. Objectives were the latest completed normal-trade 1h POC or 1h VAH known at entry. The alternative trailing configuration activated after +1R and trailed the high-water bid by 0.50R while retaining the structural stop.

All completed trade paths had 100% sampled one-second coverage and a maximum observed gap of one second. Costs include the observed spread crossing plus 2bps additional round-trip stress; exchange fee sensitivities of 0/1/2bps per side are shown separately. Funding is excluded.

## 2. Results: profile targets did not survive development

The 0bps-per-side fee case is already net of observed spread crossing and the additional 2bps round-trip stress.

| Configuration | Confirmed development mean / PF | Confirmed later mean / PF |
|---|---:|---:|
| 0.25 setup-range buffer + 1h POC | -7.78bps / 0.37 (n15) | +2.72bps / 1.58 (n10) |
| 0.50 setup-range buffer + 1h POC | -9.58bps / 0.32 (n15) | +2.11bps / 1.40 (n10) |
| 0.50 setup-range buffer + 1h VAH | -7.14bps / 0.52 (n31) | +4.27bps / 1.52 (n18) |

The POC objective was available above entry for only 25 confirmed episodes across both segments. The farther VAH objective was available more often (49 episodes), but its development mean was still materially negative. Later-period positive results cannot rescue a rule that failed in development, especially because October 21–31 is previously inspected.

## 3. Trailing exit: the only marginal candidate, still not robust

The 0.50 setup-range structural stop with a trail activated after +1R and a 0.50R giveback allowance produced:

| Cohort | Development | Later diagnostic |
|---|---:|---:|
| Confirmed mean net | +1.98bps (n52) | +2.58bps (n23) |
| Confirmed median net | +6.67bps | +3.65bps |
| Confirmed win rate | 53.8% | 56.5% |
| Confirmed profit factor | 1.11 | 1.18 |
| Confirmed 10th percentile | -62.83bps | -50.30bps |
| Median initial risk | 33.70bps | 36.54bps |
| Median holding time | 42.6 minutes | 33.6 minutes |

At 1bp per side, the confirmed development mean falls to approximately -0.02bps and later to +0.58bps. At 2bps per side it falls to -2.02bps and -1.42bps. The average win/absolute average loss ratio is below 1 in both segments. The large negative tail is incompatible with the desired high reward-to-risk standard.

The unconfirmed controls were worse on average under the same trailing configuration: -0.33bps development and -7.16bps later before exchange fees. This is directionally encouraging for the confirmation condition, but the paired daily difference is not stable:
- Development: confirmed minus control -4.73bps, 95% daily-bootstrap interval [-21.20,+10.57], with 9 of 20 paired dates positive.
- Later diagnostic: +11.45bps, interval [-3.90,+25.16], with 8 of 10 paired dates positive.

The interval includes zero in both segments. The later sample is not untouched validation.

## 4. Exit sequence and execution coverage

For the trailing configuration:
- Confirmed development: 25 trailing-stop exits, 21 structural-stop exits and 6 safety-cap exits.
- Confirmed later: 11 trailing-stop exits, 9 structural-stop exits and 3 safety-cap exits.
- Unconfirmed development: 60 trailing-stop exits, 60 structural-stop exits and 14 safety-cap exits.
- Unconfirmed later: 23 trailing-stop exits, 33 structural-stop exits and 8 safety-cap exits.

The replay has complete sampled one-second coverage, so missing path seconds are not driving the results. However, sampled quotes are not guaranteed fills. Queue priority, hidden liquidity, partial fills, market impact and funding remain outside this simulation.

## 5. Decision

**Do not promote the confirmed sell-absorption setup as a strategy.**

The event study's positive 30m/60m means did not translate into robust executable returns under structural stops and profile targets. The only configuration with positive mean in both segments was the +1R-activated trailing stop, but its edge was marginal before fees, disappeared under modest fee sensitivity in development, had profit factor only around 1.1, and suffered 50–63bps 10th-percentile losses.

This is not the requested high reward-to-risk setup. Do not tune the setup-range fraction, POC/VAH targets or trail giveback further on October data.

## 6. What to investigate next

The next independent event family should be **liquidity contraction / vacuum behaviour**:
- Measure sudden contraction in near-touch bid or ask depth.
- Separate contraction accompanied by aggressive trades (possible consumption) from contraction without comparable trade flow (possible withdrawal, but not confirmed cancellation).
- Test whether the remaining opposing depth is thin enough for modest aggressive flow to produce unusually large price impact.
- Measure whether price accelerates immediately, stalls, or reverses after depth returns.
- Compare the effect across 1s, 5s, 30s and 1m horizons, with long and short sides separate.
- Keep labels descriptive: depth contraction is not proof of cancellation, institutional intent or a stop run.

**No setup promoted.**
